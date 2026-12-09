#!/bin/bash
# Teste de estabilidade da BC-250 para jogos pesados (ex.: KytyPS5).
#   aplicar        -> guarda a config, limita a GPU a 1500 MHz e desliga o OC da CPU
#                     (depois DESLIGUE e ligue a BC-250: o OC só some com o chip sem energia)
#   gpu <MHz>      -> muda só o teto da GPU (1000-1850), vale na hora
#   restaurar      -> volta a config guardada e reaplica o OC da CPU na hora
# Uso: sudo bash scripts/bc250-teste-estabilidade.sh aplicar|gpu <MHz>|restaurar
set -euo pipefail
[ "$(id -u)" = 0 ] || exec sudo bash "$0" "$@"
G=/etc/cyan-skillfish-governor-smu/config.toml
U=${SUDO_USER:-root}
B=$(getent passwd "$U" | cut -d: -f6)/bc250-teste-estabilidade
[ -f "$G" ] || { echo "ERRO: $G não existe (governor SMU instalado?)"; exit 1; }
guardar() { mkdir -p "$B"; [ -e "$B/config.toml" ] || cp -a "$G" "$B/config.toml"; }
teto() {
  sed -i -E "s/^max = [0-9]+.*$/max = $1   # MHz (teste de estabilidade)/" "$G"
  grep -q "^max = $1 " "$G" || { echo "ERRO: não achei a linha 'max = ...' em $G"; exit 1; }
  systemctl restart cyan-skillfish-governor-smu
}
case "${1:-}" in
aplicar)
  guardar; teto 1500
  systemctl disable bc250-smu-oc 2>/dev/null || true
  echo; echo "APLICADO: GPU até 1500 MHz agora; OC da CPU desligado a partir do próximo boot."
  echo "DESLIGUE a BC-250 (não reinicie), espere 10 s e ligue de novo." ;;
gpu)
  M=${2:-}; [[ "$M" =~ ^[0-9]{4}$ ]] && [ "$M" -ge 1000 ] && [ "$M" -le 1850 ] || { echo "uso: $0 gpu <1000-1850>"; exit 1; }
  guardar; teto "$M"; echo; echo "GPU limitada a $M MHz (vale na hora)." ;;
restaurar)
  [ -e "$B/config.toml" ] || { echo "ERRO: backup não encontrado em $B"; exit 1; }
  cp -a "$B/config.toml" "$G"
  systemctl restart cyan-skillfish-governor-smu
  systemctl enable --now bc250-smu-oc 2>/dev/null || echo "(bc250-smu-oc não instalado: só a GPU foi restaurada)"
  echo; echo "RESTAURADO: config original da GPU e OC da CPU reaplicado." ;;
*) echo "uso: $0 aplicar|gpu <MHz>|restaurar"; exit 1 ;;
esac
