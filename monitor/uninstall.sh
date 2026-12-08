#!/usr/bin/env bash
# Remove o BC-250 Monitor. O código de acesso (~/.config/bc250-monitor) fica, a menos que você passe --tudo.
set -uo pipefail
systemctl --user disable --now bc250-monitor.service 2>/dev/null
rm -f "$HOME/.config/systemd/user/bc250-monitor.service"
systemctl --user daemon-reload
rm -rf "$HOME/.local/share/bc250-monitor"
[ "${1:-}" = "--tudo" ] && rm -rf "$HOME/.config/bc250-monitor"
echo "BC-250 Monitor removido."
echo "O linger do usuário continua ligado (outros serviços podem usar). Para desligar: loginctl disable-linger \$USER"
