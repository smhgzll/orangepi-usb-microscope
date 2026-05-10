#!/bin/bash
set -euo pipefail

MOUNT_POINT="${1:-/run/media/${SUDO_USER:-$USER}/armbi_root}"

if [ ! -d "$MOUNT_POINT" ]; then
  echo "Mount point not found: $MOUNT_POINT"
  echo "Usage: sudo $0 /path/to/armbi_root"
  exit 1
fi

mv "$MOUNT_POINT/etc/systemd/system/microscope.service" \
   "$MOUNT_POINT/etc/systemd/system/microscope.service.disabled" 2>/dev/null || true

rm -f "$MOUNT_POINT/etc/systemd/system/multi-user.target.wants/microscope.service"
rm -rf "$MOUNT_POINT/etc/systemd/system/getty@tty1.service.d"
mv "$MOUNT_POINT/root/.bash_profile" \
   "$MOUNT_POINT/root/.bash_profile.disabled" 2>/dev/null || true

sync

echo "Autostart disabled on mounted SD card: $MOUNT_POINT"
