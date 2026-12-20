# Runs once at power-on, before code.py, before USB is presented to the host.
# Ensures the USB HID keyboard is enabled. Nothing else.
import usb_hid

usb_hid.enable((usb_hid.Device.KEYBOARD,))
print("boot.py: HID keyboard enabled")
