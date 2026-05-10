# Orange Pi USB Microscope viewer

A small USB microscope viewer for **Orange Pi Zero 2W** with a 5-inch HDMI screen and a cheap UVC USB microscope.

The app boots into a fullscreen PyQt6/OpenCV camera viewer. It supports mirror, vertical flip, crosshair, freeze, sharpen, zoom, and snapshots.

Tested target setup:

- Orange Pi Zero 2W, 1 GB RAM
- Armbian minimal Debian/Trixie image
- 5-inch HDMI display
- USB microscope detected as `DV15 USB`
- Camera node: `/dev/video1`
- Format: MJPEG, 640x480, 10 FPS by default

> Note: On this board, `/dev/video0` can be `cedrus(orangepi allwinner hw accelerator)`, the hardware video decoder. The USB microscope was `/dev/video1` in our setup.


## 1. Flash Armbian

Use the Armbian image for **Orange Pi Zero 2W**, not Raspberry Pi Zero 2W.

Recommended image type:

```text
Debian Trixie Minimal CLI / current kernel
```

Write the `.img.xz` file to the SD card using Balena Etcher, Raspberry Pi Imager, or `dd`.

Example on Linux:

```bash
xzcat Armbian_community_..._Orangepizero2w_trixie_current_..._minimal.img.xz | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
sync
```

Replace `/dev/sdX` with the real SD card device. Do not write to a partition like `/dev/sdX1`.

Find the SD card with:

```bash
lsblk -o NAME,SIZE,LABEL,MOUNTPOINT
```

---

## 2. Optional first boot Wi-Fi setup

After flashing the SD card, mount the `armbi_root` partition on your PC.

In this setup the boot directory was:

```text
/run/media/$USER/armbi_root/boot
```

Create:

```text
/run/media/$USER/armbi_root/boot/armbian_first_run.txt
```

Use this template:

```ini
FR_general_delete_this_file_after_completion=1

FR_net_change_defaults=1
FR_net_ethernet_enabled=0
FR_net_wifi_enabled=1
FR_net_wifi_ssid='YOUR_2G_WIFI_NAME'
FR_net_wifi_key='YOUR_WIFI_PASSWORD'
FR_net_wifi_countrycode='TR'

FR_general_root_password='CHANGE_THIS_ROOT_PASSWORD'
FR_general_root_password_repeat='CHANGE_THIS_ROOT_PASSWORD'
```

A simple 2.4 GHz Wi-Fi name is recommended for the first boot. The AW859A module supports 5 GHz, but 2.4 GHz is usually safer for initial setup.

Then unmount safely:

```bash
sync
```

Boot the Orange Pi and find its IP from your router. Then SSH in:

```bash
ssh root@ORANGE_PI_IP
```

---

## 3. Fix locale if needed

If locale setup is wrong or incomplete, run:

```bash
sed -i 's/^# *\(en_US.UTF-8 UTF-8\)/\1/' /etc/locale.gen
locale-gen
update-locale LANG=en_US.UTF-8
```

Set the timezone:

```bash
timedatectl set-timezone Europe/Istanbul
```

---

## 4. Check the USB microscope

Plug in the microscope and run:

```bash
lsusb
ls /dev/video*
v4l2-ctl --list-devices
v4l2-ctl --list-formats-ext -d /dev/video1
```

Expected result in our setup:

```text
cedrus (platform:cedrus):
        /dev/video0
        /dev/media0

USB Composite Device: DV15 USB:
        /dev/video1
        /dev/video2
        /dev/media1
```

Expected useful camera format:

```text
/dev/video1:
MJPG 640x480 30/15 fps
MJPG 1920x1080 30/15 fps
```

You can also run:

```bash
./scripts/check-camera.sh
```

---

## 5. Install the viewer app

Clone this repository on the Orange Pi, or copy the folder to the Orange Pi.

Then run:

```bash
cd orangepi-usb-microscope
chmod +x scripts/*.sh
./scripts/install.sh
```

The installer does this:

- installs PyQt6, OpenCV, NumPy, Xorg, xinit, v4l-utils and usbutils
- copies the app to `/opt/microscope`
- installs the systemd service file to `/etc/systemd/system/microscope.service`

---

## 6. Manual test before enabling boot start

Always test manually first:

```bash
startx /opt/microscope/start-gui.sh -- :0 -nocursor
```

The HDMI screen should show the microscope app fullscreen.

To stop it from SSH:

```bash
pkill -f microscope.py
pkill -f xinit
pkill -f startx
```

---

## 7. Enable boot start

After the manual test works:

```bash
systemctl daemon-reload
systemctl enable microscope.service
reboot
```

The app should start automatically after boot.

The service waits 5 seconds before starting. To make boot faster or slower, edit:

```bash
nano /etc/systemd/system/microscope.service
```

Change this line:

```ini
ExecStartPre=/bin/sleep 5
```

For safer SSH access during debugging, use 20-35 seconds. For faster viewer startup, try 2-5 seconds.

Then reload:

```bash
systemctl daemon-reload
reboot
```

---

## 8. Service logs

Check service status:

```bash
systemctl status microscope.service --no-pager
```

Check logs:

```bash
journalctl -u microscope.service -e --no-pager
cat /var/log/microscope.log
cat /var/log/microscope.err
```

---

## 9. App controls

On-screen buttons:

- **H Mirror**: horizontal mirror
- **V Flip**: vertical flip
- **Cross**: center crosshair
- **Freeze**: freeze current frame
- **Sharp**: sharpen filter
- **Zoom + / Zoom - / Zoom Reset**
- **Snapshot**: save a JPEG snapshot

Keyboard shortcuts:

- `H`: horizontal mirror
- `V`: vertical flip
- `C`: crosshair
- `Space`: freeze
- `P`: snapshot
- `R`: reset zoom

Snapshots are saved to:

```text
/opt/microscope/microscope_snapshots/
```

---

## 10. Performance notes

Default settings are conservative for Orange Pi Zero 2W 1 GB:

```text
640x480
MJPEG
10 FPS
STRETCH display mode
```

If the app is too slow, keep `Sharp` disabled and reduce FPS:

```bash
nano /etc/systemd/system/microscope.service
```

Change:

```ini
Environment=MICROSCOPE_FPS=10
```

to:

```ini
Environment=MICROSCOPE_FPS=8
```

Then:

```bash
systemctl daemon-reload
reboot
```

If you only need the fastest raw viewer without the PyQt buttons, `ffplay` is lighter:

```bash
ffplay -f v4l2 \
  -input_format mjpeg \
  -video_size 640x480 \
  -framerate 15 \
  -fflags nobuffer \
  -flags low_delay \
  -framedrop \
  -an \
  -fs \
  /dev/video1
```

---

## 11. Recovery if the app blocks boot or SSH

If the Orange Pi becomes hard to access after enabling autostart, power it off and mount the SD card on your Linux PC.

Assuming the root partition is mounted here:

```text
/run/media/$USER/armbi_root
```

Run:

```bash
sudo ./scripts/disable-autostart-from-mounted-sd.sh /run/media/$USER/armbi_root
```

Or do it manually:

```bash
sudo mv /run/media/$USER/armbi_root/etc/systemd/system/microscope.service \
        /run/media/$USER/armbi_root/etc/systemd/system/microscope.service.disabled 2>/dev/null

sudo rm -f /run/media/$USER/armbi_root/etc/systemd/system/multi-user.target.wants/microscope.service
sudo rm -rf /run/media/$USER/armbi_root/etc/systemd/system/getty@tty1.service.d
sudo mv /run/media/$USER/armbi_root/root/.bash_profile \
        /run/media/$USER/armbi_root/root/.bash_profile.disabled 2>/dev/null
sync
```

Then put the SD card back into the Orange Pi and boot again.

---

## 12. Photos

### Hardware setup

![Orange Pi USB microscope hardware setup](docs/images/hardware-setup.jpg)

### Microscope display

![USB microscope image on HDMI display](docs/images/microscope-display.jpg)

## 13. License

MIT License. See `LICENSE`.