# Runs once at power-on, before code.py, before USB is presented to the host.
#   1. Enables the USB HID keyboard.
#   2. Renames the USB drive from the default CIRCUITPY to OOBEKEY, so this
#      board is distinguishable from generic CircuitPython boards (and other
#      tools that look for "CIRCUITPY" won't touch it).
#
# Label rules: <= 11 chars, uppercase, FAT-friendly (no spaces).
import storage
import usb_hid

usb_hid.enable((usb_hid.Device.KEYBOARD,))

try:
    m = storage.getmount("/")
    if m.label != "OOBEKEY":
        # Renaming the label requires a brief writable remount. Leave the drive
        # HOST-WRITABLE afterwards (readonly=False) so the flasher and you can
        # still copy files to it. Do NOT leave it host-read-only.
        storage.remount("/", readonly=False)
        m.label = "OOBEKEY"
        storage.remount("/", readonly=False)
except Exception as e:
    print("boot.py: could not set label:", e)

print("boot.py: HID keyboard enabled, drive label OOBEKEY")
