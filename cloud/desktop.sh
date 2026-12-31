#!/usr/bin/env bash
set -euo pipefail
umask 077
read -r password <"$HOME/.password"
[[ ${#password} -eq 8 ]] || { echo "Use the launcher to generate a desktop password."; exit 1; }
x11vnc -storepasswd "$password" "$HOME/.auth" >/dev/null
unset password
Xvfb :1 -screen 0 1440x900x24 -nolisten tcp &
for _ in {1..60}; do xdpyinfo >/dev/null 2>&1 && break; sleep 0.15; done
xdpyinfo >/dev/null
fluxbox >/dev/null 2>&1 &
x11vnc -display :1 -localhost -rfbport 5900 -rfbauth "$HOME/.auth" -forever -noxdamage &
websockify --web=/usr/share/novnc/ 6080 127.0.0.1:5900 &
xterm -geometry 90x23 -title "Venom terminal" -e bash -lc 'cd "$VENOM_HOME" && exec bash' &
python3 run.py > "$HOME/.launch" 2>&1 &
wait $!
