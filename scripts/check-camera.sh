#!/bin/bash
set -e

echo "=== USB devices ==="
lsusb || true

echo
echo "=== Video devices ==="
ls /dev/video* 2>/dev/null || true

echo
echo "=== V4L2 devices ==="
v4l2-ctl --list-devices || true

echo
echo "=== /dev/video1 formats ==="
v4l2-ctl --list-formats-ext -d /dev/video1 || true
