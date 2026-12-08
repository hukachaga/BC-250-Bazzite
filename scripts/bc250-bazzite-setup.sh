#!/usr/bin/env bash
# BC-250 + Bazzite: ajustes pós-instalação (guia BC-250-Bazzite).
#
#   sudo bash scripts/bc250-bazzite-setup.sh
#
# Cada etapa pergunta antes (s/N). Nada é feito sem você responder "s".
# Antes de tudo faz backup das configurações em ~/bc250-setup/backup-<data>/.
# Não reinicia sozinho.
#
# Etapas:
#   1. fixar (pin) o deploy atual do rpm-ostree, para sempre ter para onde voltar
#   2. 40 CUs: tirar o UMR_INSTANCE fixo do bc250-cu-live-manager (causa de falha no boot)
#   3. curva REV2 da GPU no cyan-skillfish-governor-smu (400–1850 MHz)
#   4. kargs do KytyPS5 (GTT 14 GiB, sched_policy=2, vm_update_mode=0, cwsr_enable=0)
#   5. grupo render para o seu usuário (KytyPS5 / ROCm)
#   6. limpeza (Flatpaks sem uso, config duplicada, lista de persistência, journal > 30 dias)
#   7. atualizar a imagem (rpm-ostree upgrade) e os Flatpaks
#
# Testado em uma BC-250 (BIOS P3.00) com a imagem
# ghcr.io/62fixolab/bazzite-bc250-patched-deck-40cu (Bazzite 44 -> 45). Use por sua conta e risco.
set -uo pipefail
[ "$(id -u)" = 0 ] || { echo "Rode com: sudo bash $0"; exit 1; }

U="${SUDO_USER:-}"
[ -n "$U" ] && [ "$U" != root ] || { echo "Rode com sudo a partir do seu usuário (não como root direto)."; exit 1; }
H=$(getent passwd "$U" | cut -d: -f6)
D="$H/bc250-setup"
TS=$(date +%Y%m%d-%H%M%S)
B="$D/backup-$TS"
mkdir -p "$B"
LOG="$D/setup-$TS.log"
exec > >(tee -a "$LOG") 2>&1

step(){ echo; echo "=================== $* ==================="; }
ok(){ echo "[ OK ] $*"; }
erro(){ echo "[ERRO] $*"; FALHAS+=("$*"); }
pergunta(){ local r; read -r -p "$1 [s/N] " r </dev/tty; [[ "$r" =~ ^[sS]$ ]]; }
FALHAS=()

step "0. Backup em $B"
for f in /etc/bc250-cu-live-manager.conf /etc/cyan-skillfish-governor-smu/config.toml \
         /etc/bc250-overclock.conf /etc/bc250-smu-oc.conf /etc/atomic-update.conf.d/bc250-power.conf; do
  [ -e "$f" ] && cp -a "$f" "$B/$(echo "$f" | tr / _)" && echo "copiado $f"
done
rpm-ostree status > "$B/rpm-ostree-status.txt" 2>&1
cat /proc/cmdline > "$B/cmdline.txt"
flatpak list --columns=application,version,installation > "$B/flatpaks.txt" 2>&1
chown -R "$U:$U" "$D"

# ---------------------------------------------------------------------------
step "1. Fixar o deploy atual"
echo "Um deploy fixado (pinned) nunca é apagado pelas atualizações: é o seu 'voltar atrás' garantido."
rpm-ostree status | grep -E "^[ *] |Version|Pinned"
if pergunta "Fixar o deploy em uso agora?"; then
  if rpm-ostree status --json | python3 -c 'import json,sys; d=json.load(sys.stdin)["deployments"]; sys.exit(0 if d[0].get("booted") else 1)'; then
    ostree admin pin 0 && ok "deploy atual (0) fixado"
  else
    erro "já existe um deploy pendente na frente; reinicie antes e rode de novo esta etapa"
  fi
fi

# ---------------------------------------------------------------------------
step "2. 40 CUs: deixar o bc250-cu-live-manager achar a GPU sozinho"
C=/etc/bc250-cu-live-manager.conf
if [ ! -e "$C" ]; then
  echo "$C não existe: o bc250-cu-live-manager não está instalado. Pulando."
elif grep -q '^UMR_INSTANCE=' "$C"; then
  echo "Encontrado: $(grep '^UMR_INSTANCE=' "$C")"
  echo "O número do dispositivo da GPU (DRI 0 ou 1) muda de um boot para outro (simpledrm x amdgpu)."
  echo "Com ele fixo, o serviço falha nos boots em que a ordem muda. Sem a linha, o script acha a GPU pelo PCI."
  if pergunta "Remover a linha UMR_INSTANCE?"; then
    sed -i '/^UMR_INSTANCE=/d' "$C" && ok "linha UMR_INSTANCE removida"
  fi
else
  ok "nada a fazer: UMR_INSTANCE já não está fixo"
fi

# ---------------------------------------------------------------------------
step "3. Curva REV2 da GPU (400–1850 MHz)"
G=/etc/cyan-skillfish-governor-smu/config.toml
if [ ! -e "$G" ]; then
  echo "$G não existe: o cyan-skillfish-governor-smu não está instalado. Pulando."
else
  cat <<'TXT'
Pontos (MHz/mV): 400/700 1000/720 1300/790 1500/820 1600/840 1700/860 1800/875 1850/885
Throttle em 75 °C, volta aos 70 °C. É a curva "REV2" do guia KytyPS5 para BC-250 (mais tensão que
as curvas agressivas de undervolt, pensada para 40 CUs). Cada chip é diferente: teste a estabilidade.
TXT
  if pergunta "Aplicar a curva REV2?"; then
    cat > "$G" <<'EOF'
# Curva REV2 (guia KytyPS5 para BC-250). Backup do arquivo anterior em ~/bc250-setup/backup-*/
[timing.intervals]
sample = 250
adjust = 100_000

[gpu-usage]
fix-metrics = true
fix-freq = true
method = "busy-flag" # "busy-flag" or "process"
flush-every = 10

[gpu]
set-method = "smu"  # "smu" or "kernel"

[dbus]
enabled = true

[frequency-range]
min = 400    # MHz
max = 1850   # MHz

# MHz/ms
[timing.ramp-rates]
normal = 1
burst = 50

[timing]
burst-samples = 60
down-events = 5

[frequency-thresholds]
adjust = 10

[load-target]
upper = 0.65
lower = 0.50

[temperature]
throttling = 75
throttling_recovery = 70

[[safe-points]]
frequency = 400
voltage = 700

[[safe-points]]
frequency = 1000
voltage = 720

[[safe-points]]
frequency = 1300
voltage = 790

[[safe-points]]
frequency = 1500
voltage = 820

[[safe-points]]
frequency = 1600
voltage = 840

[[safe-points]]
frequency = 1700
voltage = 860

[[safe-points]]
frequency = 1800
voltage = 875

[[safe-points]]
frequency = 1850
voltage = 885
EOF
    systemctl restart cyan-skillfish-governor-smu
    sleep 4
    if systemctl is-active --quiet cyan-skillfish-governor-smu && \
       journalctl -u cyan-skillfish-governor-smu --since "-20s" --no-pager | grep -q "SMU communication verified"; then
      journalctl -u cyan-skillfish-governor-smu --since "-20s" --no-pager | grep -E "verified|range" | sed 's/^.*\]: //'
      ok "governor ativo com a curva REV2"
    else
      erro "governor não subiu com a curva nova; voltando o backup"
      cp -a "$B/_etc_cyan-skillfish-governor-smu_config.toml" "$G"
      systemctl restart cyan-skillfish-governor-smu
    fi
  fi
fi

# ---------------------------------------------------------------------------
step "4. Kargs do KytyPS5"
echo "ttm.pages_limit=3670016 (GTT de 14 GiB), amdgpu.sched_policy=2, amdgpu.vm_update_mode=0, amdgpu.cwsr_enable=0"
echo "Só são necessários para o emulador de PS5 (KytyPS5-Native). Valem a partir do próximo boot."
if pergunta "Adicionar esses kargs?"; then
  if rpm-ostree kargs \
      --append-if-missing=ttm.pages_limit=3670016 \
      --append-if-missing=amdgpu.sched_policy=2 \
      --append-if-missing=amdgpu.vm_update_mode=0 \
      --append-if-missing=amdgpu.cwsr_enable=0; then
    ok "kargs gravados (entram no próximo boot)"
  else
    erro "rpm-ostree kargs falhou"
  fi
fi

# ---------------------------------------------------------------------------
step "5. Grupo render para $U"
if id -nG "$U" | grep -qw render; then
  ok "$U já está no grupo render"
elif pergunta "Adicionar $U ao grupo render (acesso a /dev/kfd, usado pelo KytyPS5)?"; then
  # No Bazzite o grupo render vem em /usr/lib/group; o usermod precisa dele em /etc/group.
  grep -q '^render:' /etc/group || grep '^render:' /usr/lib/group >> /etc/group
  if [ -e /etc/gshadow ] && ! grep -q '^render:' /etc/gshadow; then echo 'render:!::' >> /etc/gshadow; fi
  usermod -aG render "$U" && ok "$U adicionado ao grupo render (vale no próximo login)"
fi

# ---------------------------------------------------------------------------
step "6. Limpeza"
if pergunta "Remover runtimes Flatpak sem uso, config duplicada, itens inexistentes da lista de persistência e journal com mais de 30 dias?"; then
  flatpak uninstall --system --unused -y --noninteractive && ok "runtimes Flatpak sem uso removidos"
  if [ -e /etc/bc250-overclock.conf ] && [ -e /etc/bc250-smu-oc.conf ] && cmp -s /etc/bc250-overclock.conf /etc/bc250-smu-oc.conf; then
    rm -f /etc/bc250-overclock.conf && ok "/etc/bc250-overclock.conf (cópia idêntica do bc250-smu-oc.conf, sem uso) removido"
  fi
  A=/etc/atomic-update.conf.d/bc250-power.conf
  if [ -e "$A" ]; then
    tmp=$(mktemp)
    while IFS= read -r l; do
      if [[ -z "$l" || "$l" == \#* || -e "$l" ]]; then printf '%s\n' "$l"; else echo "  removida da lista: $l" >&2; fi
    done < "$A" > "$tmp"
    cat "$tmp" > "$A"; rm -f "$tmp"; ok "lista de persistência limpa"
  fi
  journalctl --vacuum-time=30d >/dev/null 2>&1 && ok "journal com mais de 30 dias apagado"
fi

# ---------------------------------------------------------------------------
step "7. Atualizar a imagem e os Flatpaks"
if pergunta "Rodar rpm-ostree upgrade e flatpak update agora?"; then
  if rpm-ostree upgrade; then ok "atualização baixada; entra no próximo boot"; else erro "rpm-ostree upgrade falhou"; fi
  flatpak update --system -y --noninteractive && ok "Flatpaks atualizados"
fi
rpm-ostree status | grep -E "^[ *] |Version|Pinned|Layered|Local"
echo "-- kargs do próximo boot:"; rpm-ostree kargs

step "RESUMO"
echo "Log: $LOG"
if [ ${#FALHAS[@]} -eq 0 ]; then echo "Tudo OK."; else printf 'Falhas:\n'; printf '  - %s\n' "${FALHAS[@]}"; fi
chown -R "$U:$U" "$D"
echo
if pergunta "Reiniciar agora?"; then systemctl reboot; else echo "Reinicie quando quiser: systemctl reboot"; fi
