#!/bin/bash
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root: sudo ./scripts/install.sh"
  exit 1
fi

apt update
apt install -y \
  python3-pyqt6 \
  python3-opencv \
  python3-numpy \
  xorg \
  xinit \
  v4l-utils \
  usbutils

mkdir -p /opt/microscope
cp src/microscope.py /opt/microscope/microscope.py
cp scripts/start-gui.sh /opt/microscope/start-gui.sh
chmod +x /opt/microscope/microscope.py /opt/microscope/start-gui.sh

cp systemd/microscope.service /etc/systemd/system/microscope.service
systemctl daemon-reload

echo "Installed."
echo "Test manually first:"
echo "  startx /opt/microscope/start-gui.sh -- :0 -nocursor"
echo "Then enable boot start:"
echo "  systemctl enable microscope.service"
echo "  reboot"
