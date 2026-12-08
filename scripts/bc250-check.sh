#!/usr/bin/env bash
# BC-250 + Bazzite: conferência rápida, somente leitura (não precisa de sudo).
#   bash scripts/bc250-check.sh
export LC_ALL=C
ok(){ printf '  [ OK ] %s\n' "$*"; }
av(){ printf '  [AVISO] %s\n' "$*"; }
GPU=""
for d in /sys/class/drm/card[0-9]*/device; do
  [ "$(cat "$d/device" 2>/dev/null)" = 0x13fe ] && { GPU=$(readlink -f "$d"); break; }
done

echo "== Sistema"
grep -E '^(PRETTY_NAME|VERSION)=' /etc/os-release | sed 's/^/  /'
echo "  kernel $(uname -r)"
rpm-ostree status 2>/dev/null | grep -E '^\* ' | sed 's/^/  /'

echo "== CPU"
T=$(nproc --all)
[ "$T" -ge 16 ] && ok "$T threads (8 núcleos destravados)" || av "$T threads: os 8 núcleos não estão destravados (bc250-core-unlock)"
systemctl is-enabled --quiet bc250-core-unlock 2>/dev/null && ok "bc250-core-unlock habilitado" || av "bc250-core-unlock não habilitado"
journalctl -b -u bc250-smu-oc --no-pager -o cat 2>/dev/null | grep -m1 Applying | sed 's/^/  [ OK ] undervolt da CPU: /' \
  || av "bc250-smu-oc não aplicou nada neste boot"

echo "== GPU"
[ -n "$GPU" ] && ok "BC-250 em $GPU" || av "GPU 1002:13fe não encontrada"
R=$(journalctl -b -u bc250-cu-live-manager --no-pager -o cat 2>/dev/null | grep -m1 -E 'OK|ERR|failed')
case "$R" in *OK*) ok "40 CUs: $R";; "") av "bc250-cu-live-manager não rodou neste boot";; *) av "40 CUs: $R";; esac
grep -q '^UMR_INSTANCE=' /etc/bc250-cu-live-manager.conf 2>/dev/null && av "UMR_INSTANCE está fixo em /etc/bc250-cu-live-manager.conf (pode falhar no boot)"
systemctl is-active --quiet cyan-skillfish-governor-smu && ok "governor ativo: $(journalctl -b -u cyan-skillfish-governor-smu --no-pager -o cat | grep -o 'allowed frequency range [^ ]*' | tail -1)" \
  || av "cyan-skillfish-governor-smu parado"
if [ -n "$GPU" ]; then
  echo "  VRAM $(( $(cat "$GPU/mem_info_vram_total")/1048576 )) MiB · GTT $(( $(cat "$GPU/mem_info_gtt_total")/1073741824 )) GiB"
fi

echo "== KytyPS5"
for p in "ttm/parameters/pages_limit 3670016" "amdgpu/parameters/sched_policy 2" "amdgpu/parameters/vm_update_mode 0" "amdgpu/parameters/cwsr_enable 0"; do
  set -- $p; v=$(cat "/sys/module/$1" 2>/dev/null)
  [ "$v" = "$2" ] && ok "${1%%/*}.${1##*/}=$v" || av "${1%%/*}.${1##*/}=$v (esperado $2)"
done
id -nG | grep -qw render && ok "usuário no grupo render" || av "usuário fora do grupo render"
systemctl is-active --quiet kyty-lodhw 2>/dev/null && ok "helper kyty-lodhw rodando" || echo "  [ -- ] helper kyty-lodhw não instalado"

echo "== Tela"
for c in /sys/class/drm/card*-*/status; do
  n=${c%/status}; echo "  $(basename "$n"): $(cat "$c")"
done

echo "== Serviços com falha"
F=$(systemctl --failed --no-legend); [ -z "$F" ] && ok "nenhum" || echo "$F" | sed 's/^/  /'
