#!/bin/bash
set -e

cd /opt/microscope

export DISPLAY=:0
export QT_QPA_PLATFORM=xcb
export PYTHONUNBUFFERED=1

# Keep HDMI output awake.
xset -dpms 2>/dev/null || true
xset s off 2>/dev/null || true
xset s noblank 2>/dev/null || true

exec /usr/bin/python3 /opt/microscope/microscope.py
