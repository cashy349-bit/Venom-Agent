FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
 python3 python3-pil python3-cryptography ca-certificates firefox-esr fonts-dejavu-core fluxbox xterm \
 x11vnc xvfb x11-utils novnc websockify tini dbus-x11 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 1000 venom && install -d -o venom -g venom /home/venom/workspace
WORKDIR /opt/venom
COPY run.py vault.py ./
COPY venom ./venom
COPY ui ./ui
COPY companion ./companion
COPY examples ./examples
COPY cloud/desktop.sh /opt/venom/desktop.sh
USER venom
ENV DISPLAY=:1 VENOM_HOME=/home/venom/workspace PYTHONDONTWRITEBYTECODE=1 BROWSER=/usr/bin/firefox-esr
EXPOSE 6080
ENTRYPOINT ["/usr/bin/tini","--","bash","-c","umask 077; read -r secret; echo \"$secret\" > \"$HOME/.password\"; unset secret; exec bash /opt/venom/desktop.sh"]
