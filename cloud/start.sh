#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
command -v docker >/dev/null || { echo "Install Docker and start its daemon first."; exit 1; }
docker build -t venom-desktop:1.3 -f cloud/Dockerfile .
secret=$(mktemp)
trap 'rm -f "$secret"' EXIT
python3 -c 'import secrets,string; print("".join(secrets.choice(string.ascii_letters+string.digits) for i in range(8)))' > "$secret"
printf 'Private desktop password for this session  %s\n' "$(cat "$secret")"
printf 'Open http://127.0.0.1:6080/vnc.html on the host or through your SSH tunnel.\n'
docker run --rm --name venom-desktop --shm-size=1g --security-opt no-new-privileges=true \
 --mount type=volume,source=venom-workspace,target=/home/venom/workspace \
 -p 127.0.0.1:6080:6080 -i venom-desktop:1.3 < "$secret"
