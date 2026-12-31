#!/data/data/com.termux/files/usr/bin/bash
set -eu
cd "$(dirname "$0")"
export COMPANION_PORT="${COMPANION_PORT:-8791}"
echo "Venom Agent 1.3 / Android companion"
echo "Open the complete private launch link in your browser."
echo "In Studio > Devices, create a key with monitor and submit."
echo "Pair the Android app with http://127.0.0.1:$COMPANION_PORT and that device key."
exec bash Start-Termux.sh
