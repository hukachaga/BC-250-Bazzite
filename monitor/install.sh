#!/usr/bin/env bash
# Instala o BC-250 Monitor como serviço do seu usuário (não precisa de sudo).
#   bash monitor/install.sh            (porta padrão 8250)
#   PORT=9000 bash monitor/install.sh
set -euo pipefail
PORT="${PORT:-8250}"
SRC="$(cd "$(dirname "$0")" && pwd)"
DST="$HOME/.local/share/bc250-monitor"
UNIT="$HOME/.config/systemd/user/bc250-monitor.service"

mkdir -p "$DST" "$(dirname "$UNIT")"
cp "$SRC"/{bc250_monitor.py,index.html,manifest.json,sw.js,icon-192.png,icon-512.png,icon-maskable.png,apple-touch-icon.png,favicon.png} "$DST/"
sed "s/--port 8250/--port $PORT/; s/porta 8250/porta $PORT/" "$SRC/bc250-monitor.service" > "$UNIT"

systemctl --user daemon-reload
systemctl --user enable --now bc250-monitor.service
systemctl --user restart bc250-monitor.service
# "linger": o serviço sobe no boot, antes de qualquer login
loginctl enable-linger "$USER" 2>/dev/null || echo "Aviso: não consegui ativar o linger; o painel só sobe depois do login."

sleep 2
systemctl --user is-active --quiet bc250-monitor || { journalctl --user -u bc250-monitor -n 20 --no-pager; exit 1; }

IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<NF;i++) if($i=="src") print $(i+1)}')
echo
echo "BC-250 Monitor rodando."
echo "  Endereço:          http://${IP:-<ip-da-bc250>}:$PORT"
echo "  Código de acesso:  $(cat "$HOME/.config/bc250-monitor/token")   (arquivo ~/.config/bc250-monitor/token)"
if command -v firewall-cmd >/dev/null && ! firewall-cmd --query-port="$PORT/tcp" >/dev/null 2>&1; then
  if ! firewall-cmd --list-ports 2>/dev/null | grep -q '1025-65535/tcp'; then
    echo
    echo "Se outro aparelho não conseguir abrir, libere a porta no firewall:"
    echo "  sudo firewall-cmd --permanent --add-port=$PORT/tcp && sudo firewall-cmd --reload"
  fi
fi
