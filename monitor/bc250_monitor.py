#!/usr/bin/env python3
"""BC-250 Monitor — painel web de monitoramento (somente leitura).

Lê /sys e /proc (CPU, GPU, VRAM/GTT, RAM, temperaturas, ventoinhas, rede) e
serve uma página para o celular ou outro PC da rede local.
Nunca escreve em sensores, clocks, tensões ou no governor.

Uso:  python3 bc250_monitor.py [--port 8250]
Código de acesso: ~/.config/bc250-monitor/token (gerado no primeiro uso).
"""
import argparse
import glob
import hmac
import json
import os
import re
import secrets
import struct
import subprocess
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

INTERVAL = 1.0          # segundos entre leituras
HISTORY = 600           # 10 minutos de histórico
CONF_DIR = Path.home() / ".config" / "bc250-monitor"
TOKEN_FILE = CONF_DIR / "token"
COOKIE = "bc250mon"


# ---------------------------------------------------------------- leitura --
def rd(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def rd_int(path, default=None):
    v = rd(path)
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def find_hwmon(name):
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        if rd(h + "/name") == name:
            return h
    return None


def find_gpu():
    for d in glob.glob("/sys/class/drm/card[0-9]*/device"):
        if rd(d + "/vendor") == "0x1002" and rd(d + "/device") == "0x13fe":
            return os.path.realpath(d)
    return None


def labeled(hw, kind):
    """{label: valor} para temp/fan/in de um hwmon."""
    out = {}
    if not hw:
        return out
    for lab in glob.glob(f"{hw}/{kind}*_label"):
        base = lab[: -len("_label")]
        v = rd_int(base + "_input")
        if v is not None:
            out[rd(lab)] = v
    return out


class CpuStat:
    def __init__(self):
        self.prev = {}

    def sample(self):
        usage = {}
        with open("/proc/stat") as f:
            for line in f:
                if not line.startswith("cpu"):
                    break
                p = line.split()
                vals = list(map(int, p[1:9]))
                idle = vals[3] + vals[4]
                total = sum(vals)
                key = p[0]
                if key in self.prev:
                    pt, pi = self.prev[key]
                    dt, di = total - pt, idle - pi
                    usage[key] = round(100.0 * (dt - di) / dt, 1) if dt > 0 else 0.0
                self.prev[key] = (total, idle)
        return usage


def cpu_mhz():
    mhz = []
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("cpu MHz"):
                    mhz.append(round(float(line.split(":")[1])))
    except OSError:
        pass
    return mhz


def meminfo():
    m = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":", 1)
            m[k] = int(v.split()[0]) * 1024
    return m


def gpu_metrics(gpu):
    """Campos úteis do gpu_metrics v2.x (APU). 0xffff = sem dado."""
    try:
        with open(gpu + "/gpu_metrics", "rb") as f:
            b = f.read()
    except OSError:
        return {}
    if len(b) < 112 or b[2] != 2:
        return {}
    u16 = lambda off: struct.unpack_from("<H", b, off)[0]
    ok = lambda v: None if v == 0xFFFF else v
    tg = ok(u16(4))
    act = ok(u16(28))
    return {
        # Na BC-250: temperatura em centésimos de °C, atividade em centésimos de %, potência em mW
        "temp_gfx": None if tg is None else tg / 100,
        "gfx_activity": None if act is None else min(100.0, round(act / 100, 1)),
        "socket_power_w": None if ok(u16(40)) is None else u16(40) / 1000,
        "socclk": ok(u16(78)),
        "fclk": ok(u16(82)),
        "uclk": ok(u16(80)),
        "throttle_status": struct.unpack_from("<I", b, 108)[0],
    }


def cu_profile():
    """CUs roteadas pelo perfil de boot do bc250-cu-live-manager."""
    conf = rd("/etc/bc250-cu-live-manager.conf", "") or ""
    m = re.search(r"^BC250_WGP_MASKS=(.+)$", conf, re.M)
    if not m:
        return None
    total = 0
    for mask in m.group(1).split(","):
        try:
            total += bin(int(mask.strip(), 16) & 0x1F).count("1") * 2
        except ValueError:
            return None
    return total


def driver_cus():
    try:
        out = subprocess.run(["journalctl", "-k", "-b", "--no-pager", "-g", "active_cu_number"],
                             capture_output=True, text=True, timeout=5).stdout
        m = re.findall(r"active_cu_number (\d+)", out)
        return int(m[-1]) if m else None
    except Exception:
        return None


def unit_active(unit):
    try:
        return subprocess.run(["systemctl", "is-active", unit], capture_output=True,
                              text=True, timeout=3).stdout.strip()
    except Exception:
        return "?"


def governor_props():
    """Lê (só lê) faixa e limites do cyan-skillfish-governor-smu pelo D-Bus."""
    try:
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

        def get(path, iface, prop):
            r = bus.call_sync("com.cyanskillfish.Governor", path, "org.freedesktop.DBus.Properties",
                              "Get", GLib.Variant("(ss)", (iface, prop)), None,
                              Gio.DBusCallFlags.NONE, 1500, None)
            return r.unpack()[0]
        base = "/com/cyanskillfish/Governor"
        return {
            "min": get(base + "/Range/Current", "com.cyanskillfish.Governor.Range", "Min"),
            "max": get(base + "/Range/Current", "com.cyanskillfish.Governor.Range", "Max"),
            "throttle_c": get(base, "com.cyanskillfish.Governor.PerformanceMode", "TemperatureThrottling"),
            "recovery_c": get(base, "com.cyanskillfish.Governor.PerformanceMode", "TemperatureRecovery"),
        }
    except Exception:
        return None


def _disk_of(dev):
    """/dev/nvme0n1p3 -> (modelo, tamanho em bytes) do disco físico."""
    try:
        part = os.path.realpath("/sys/class/block/" + os.path.basename(dev))
        disk = part if os.path.exists(part + "/device") else os.path.dirname(part)
        model = (rd(disk + "/device/model") or "").strip()
        size = (rd_int(disk + "/size") or 0) * 512
        rot = rd(disk + "/queue/rotational") == "1"
        return model, size, os.path.basename(disk), rot
    except OSError:
        return "", 0, "", False


def storage():
    """Uso de cada disco (um ponto de montagem por partição). Só statvfs: não lê arquivos."""
    def prio(m):
        if m == "/var/home": return 0
        if m == "/home": return 1
        if m.startswith(("/run/media/", "/media/", "/mnt/", "/var/mnt/")): return 2
        if m == "/": return 3
        return 9
    best = {}
    try:
        with open("/proc/mounts") as f:
            for line in f:
                dev, mnt, fs = line.split()[:3]
                mnt = mnt.replace("\\040", " ")      # espaço no nome vem como \040
                if not dev.startswith("/dev/") or fs in ("squashfs", "iso9660") or mnt.startswith("/boot"):
                    continue
                # btrfs monta a mesma partição em vários lugares: fica o mais significativo
                if dev not in best or prio(mnt) < prio(best[dev][1]):
                    best[dev] = (dev, mnt, fs)
    except OSError:
        return []
    out = []
    for dev, mnt, fs in sorted(best.values(), key=lambda x: prio(x[1])):
        if prio(mnt) == 9:
            continue
        try:
            st = os.statvfs(mnt)
        except OSError:
            continue
        total = st.f_blocks * st.f_frsize
        if total < 1 << 30:          # menos de 1 GiB: partição de sistema, não interessa
            continue
        model, dsize, dname, rot = _disk_of(dev)
        out.append({
            "mount": mnt, "fs": fs, "device": dname, "model": model, "disk_size": dsize, "hdd": rot,
            "total": total, "free": st.f_bavail * st.f_frsize,
            "used": (st.f_blocks - st.f_bfree) * st.f_frsize,
            "system": mnt in ("/var/home", "/home", "/"),
        })
    return out


def net_iface():
    for n in sorted(os.listdir("/sys/class/net")):
        if n != "lo" and rd(f"/sys/class/net/{n}/operstate") == "up":
            return n
    return None


def os_info():
    rel = {}
    for line in (rd("/etc/os-release", "") or "").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            rel[k] = v.strip('"')
    return {"os": rel.get("PRETTY_NAME") or rel.get("NAME", "Linux"),
            "version": rel.get("VERSION", ""), "kernel": os.uname().release,
            "host": os.uname().nodename}


# --------------------------------------------------------------- amostrador --
class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.gpu = find_gpu()
        self.hw = {n: find_hwmon(n) for n in ("amdgpu", "k10temp", "nct6686", "nct6687", "nvme", "mt7921_phy0")}
        self.cpu = CpuStat()
        self.hist = deque(maxlen=HISTORY)
        self.now = {}
        self.lock = threading.Lock()
        self.slow = {}
        self.slow_at = 0
        self.net_prev = None
        self.io_prev = {}
        self.volt = {}
        self.volt_at = 0
        self.static = os_info()
        self.static["threads"] = os.cpu_count()

    def slow_fields(self):
        if time.time() - self.slow_at < 15 and self.slow:
            return self.slow
        self.slow = {
            "governor": governor_props(),
            "governor_state": unit_active("cyan-skillfish-governor-smu"),
            "cu_service": unit_active("bc250-cu-live-manager"),
            "cu_profile": cu_profile(),
            "cu_driver": driver_cus(),
            "kyty_helper": unit_active("kyty-lodhw"),
        }
        self.slow_at = time.time()
        return self.slow

    def disks(self, t):
        """Espaço (statvfs, sem ler arquivos) + velocidade de leitura/escrita, a cada segundo."""
        out = storage()
        for d in out:
            st = (rd(f"/sys/block/{d['device']}/stat") or "").split()
            if len(st) < 7:
                continue
            r, w = int(st[2]) * 512, int(st[6]) * 512      # setores lidos/escritos
            prev = self.io_prev.get(d["device"])
            if prev and t > prev[2]:
                d["read_bps"] = max(0, (r - prev[0]) / (t - prev[2]))
                d["write_bps"] = max(0, (w - prev[1]) / (t - prev[2]))
            self.io_prev[d["device"]] = (r, w, t)
        return out

    def read(self):
        t = time.time()
        usage = self.cpu.sample()
        mhz = cpu_mhz()
        hw = self.hw
        k10 = labeled(hw["k10temp"], "temp")
        board = hw["nct6686"] or hw["nct6687"]
        b_t = labeled(board, "temp")
        b_f = labeled(board, "fan")
        nv = labeled(hw["nvme"], "temp")
        m = meminfo()
        g = self.gpu
        # GPU: cada leitura do amdgpu vira um pedido ao SMU, que o governor também usa.
        # Por isso: UMA leitura do gpu_metrics por segundo (temperatura, carga, potência)
        # + o clock logo em seguida (o driver reaproveita a tabela recém-lida),
        # e as tensões só a cada 5 s. Antes eram ~6 leituras por segundo.
        gm = gpu_metrics(g) if g else {}
        sclk = rd_int(hw["amdgpu"] + "/freq1_input") if hw["amdgpu"] else None
        if hw["amdgpu"] and (t - self.volt_at >= 5 or not self.volt):
            self.volt = labeled(hw["amdgpu"], "in")
            self.volt_at = t
        ag_in = self.volt
        gtemp = gm.get("temp_gfx")
        gpow = gm.get("socket_power_w")
        if gtemp is None and hw["amdgpu"]:          # reserva, se o gpu_metrics faltar
            gtemp = (rd_int(hw["amdgpu"] + "/temp1_input") or 0) / 1000
        if gpow is None and hw["amdgpu"]:
            gpow = (rd_int(hw["amdgpu"] + "/power1_average") or 0) / 1e6
        # PWM das ventoinhas (fanN -> pwmN), em %
        pwm = {}
        if board:
            for lab_f in glob.glob(board + "/fan*_label"):
                n = re.search(r"fan(\d+)_label$", lab_f).group(1)
                v = rd_int(f"{board}/pwm{n}")
                if v is not None:
                    pwm[rd(lab_f)] = round(v * 100 / 255)

        # rede
        iface = net_iface()
        rx = tx = None
        if iface:
            r = rd_int(f"/sys/class/net/{iface}/statistics/rx_bytes", 0)
            s = rd_int(f"/sys/class/net/{iface}/statistics/tx_bytes", 0)
            if self.net_prev and self.net_prev[0] == iface:
                dt = t - self.net_prev[3]
                if dt > 0:
                    rx = (r - self.net_prev[1]) / dt
                    tx = (s - self.net_prev[2]) / dt
            self.net_prev = (iface, r, s, t)

        temps = {}
        if "Tctl" in k10:
            temps["CPU (Tctl)"] = k10["Tctl"] / 1000
        if gtemp is not None:
            temps["GPU (edge)"] = gtemp
        for lab, v in b_t.items():
            if v > 0:
                temps[f"Placa: {lab}"] = v / 1000
        if "Composite" in nv:
            temps["NVMe"] = nv["Composite"] / 1000
        wifi = rd_int((hw["mt7921_phy0"] or "/x") + "/temp1_input")
        if wifi:
            temps["Wi-Fi"] = wifi / 1000

        snap = {
            "t": round(t, 1),
            "cpu": {
                "total": usage.get("cpu"),
                "threads": [usage.get(f"cpu{i}") for i in range(len(mhz) or os.cpu_count())],
                "mhz": mhz,
                "mhz_max": max(mhz) if mhz else None,
                "mhz_avg": round(sum(mhz) / len(mhz)) if mhz else None,
                "temp": k10.get("Tctl", 0) / 1000 if k10 else None,
                "load": [round(x, 2) for x in os.getloadavg()],
            },
            "gpu": {
                "sclk": sclk,
                "vddgfx": ag_in.get("vddgfx"),
                "vddnb": ag_in.get("vddnb"),
                "power": gpow,
                "temp": gtemp,
                "activity": gm.get("gfx_activity"),
                "fclk": gm.get("fclk"),
                "uclk": gm.get("uclk"),
            },
            "mem": {
                "ram_total": m.get("MemTotal"), "ram_avail": m.get("MemAvailable"),
                "swap_total": m.get("SwapTotal"), "swap_free": m.get("SwapFree"),
                "zswap": m.get("Zswap"), "zswapped": m.get("Zswapped"),
                "vram_total": rd_int(g + "/mem_info_vram_total") if g else None,
                "vram_used": rd_int(g + "/mem_info_vram_used") if g else None,
                "gtt_total": rd_int(g + "/mem_info_gtt_total") if g else None,
                "gtt_used": rd_int(g + "/mem_info_gtt_used") if g else None,
            },
            "temps": temps,
            "fans": {k: v for k, v in b_f.items() if v > 0},
            "fan_pwm": {k: pwm[k] for k, v in b_f.items() if v > 0 and k in pwm},
            "net": {"iface": iface, "rx": rx, "tx": tx},
            "storage": self.disks(t),
        }
        if snap["gpu"]["sclk"]:
            snap["gpu"]["sclk"] = round(snap["gpu"]["sclk"] / 1e6)
        snap.update(self.slow_fields())
        return snap

    def run(self):
        self.cpu.sample()
        time.sleep(0.5)
        while True:
            t0 = time.time()
            try:
                s = self.read()
                with self.lock:
                    self.now = s
                    self.hist.append({
                        "t": s["t"], "cpu": s["cpu"]["total"], "gpu": s["gpu"]["activity"],
                        "sclk": s["gpu"]["sclk"], "ct": s["cpu"]["temp"], "gt": s["gpu"]["temp"],
                        "pw": s["gpu"]["power"],
                        "gtt": s["mem"]["gtt_used"], "ram": (s["mem"]["ram_total"] or 0) - (s["mem"]["ram_avail"] or 0),
                    })
            except Exception as e:  # nunca derrubar o serviço por um sensor
                with self.lock:
                    self.now = {"error": str(e), "t": time.time()}
            time.sleep(max(0.05, INTERVAL - (time.time() - t0)))


# ------------------------------------------------------------------- HTTP --
def load_token():
    CONF_DIR.mkdir(parents=True, exist_ok=True)
    if not TOKEN_FILE.exists():
        TOKEN_FILE.write_text("".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6)) + "\n")
        TOKEN_FILE.chmod(0o600)
    return TOKEN_FILE.read_text().strip()


SAMPLER = None
TOKEN = None
SESSIONS = set()
SESS_FILE = CONF_DIR / "sessions"
PAGE = Path(__file__).with_name("index.html")
STATIC = {  # arquivos do "modo app" (PWA); não contêm dados, então dispensam login
    "/manifest.json": "application/manifest+json",
    "/sw.js": "text/javascript; charset=utf-8",
    "/icon-192.png": "image/png",
    "/icon-512.png": "image/png",
    "/icon-maskable.png": "image/png",
    "/apple-touch-icon.png": "image/png",
    "/favicon.png": "image/png",
}


def add_session(sid):
    """Guarda a sessão (aparelho que digitou o código) para sobreviver a reinícios."""
    SESSIONS.add(sid)
    SESS_FILE.write_text("\n".join(list(SESSIONS)[-50:]) + "\n")
    SESS_FILE.chmod(0o600)


class Handler(BaseHTTPRequestHandler):
    server_version = "BC250Monitor/1.0"

    def log_message(self, *a):
        pass

    def authed(self):
        c = self.headers.get("Cookie", "")
        for part in c.split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE and v in SESSIONS:
                return True
        return False

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if path in STATIC:
            f = PAGE.with_name(path.lstrip("/"))
            if f.is_file():
                return self.send(200, f.read_bytes(), STATIC[path])
        if path == "/api/now":
            if not self.authed():
                return self.send(401, '{"auth":false}')
            with SAMPLER.lock:
                return self.send(200, json.dumps({**SAMPLER.now, "static": SAMPLER.static}))
        if path == "/api/history":
            if not self.authed():
                return self.send(401, '{"auth":false}')
            with SAMPLER.lock:
                return self.send(200, json.dumps(list(SAMPLER.hist)))
        self.send(404, '{"erro":"não encontrado"}')

    def do_POST(self):
        if self.path != "/api/login":
            return self.send(404, "{}")
        n = min(int(self.headers.get("Content-Length", 0) or 0), 256)
        body = self.rfile.read(n).decode(errors="ignore")
        code = (parse_qs(body).get("code") or [""])[0].strip().upper()
        time.sleep(0.4)  # freia tentativas em série
        if hmac.compare_digest(code, TOKEN):
            sid = secrets.token_urlsafe(24)
            add_session(sid)
            return self.send(200, '{"ok":true}', extra={
                "Set-Cookie": f"{COOKIE}={sid}; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict"})
        self.send(403, '{"ok":false}')


def main():
    global SAMPLER, TOKEN
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8250)
    ap.add_argument("--bind", default="0.0.0.0")
    a = ap.parse_args()
    TOKEN = load_token()
    if SESS_FILE.exists():
        SESSIONS.update(x for x in SESS_FILE.read_text().split() if x)
    SAMPLER = Sampler()
    SAMPLER.start()
    srv = ThreadingHTTPServer((a.bind, a.port), Handler)
    print(f"BC-250 Monitor em http://{a.bind}:{a.port}  (código em {TOKEN_FILE})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
