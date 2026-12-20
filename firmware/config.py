# Settings for the OOBE local-account injector.

# Keyboard layout of the TARGET PC at OOBE. Must match, or symbols like " \ @
# come out wrong. Windows OOBE uses the layout for its region.
#   "UK" = English (United Kingdom)
#   "US" = English (United States)
LAYOUT = "UK"

# WS2812 NeoPixel byte order. This board uses RGB (not the common GRB), so
# without this the red/green status colours come out swapped.
PIXEL_ORDER = "RGB"

# Master switch. Leave False while working on the board from your own PC.
# Set True for real OOBE use.
ARMED = True

# Safe keystroke self-test. When True, does NOT send Shift+F10 and does NOT run
# any command; it just types TEST_MARKER into the focused window (open Notepad
# first). Use on your own PC to prove typing. Set False for real OOBE use.
TEST_MODE = False
TEST_MARKER = r"if exist %SystemRoot%\System32\oobe\BypassNRO.cmd (BypassNRO) else (reg add HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE /v BypassNRO /t REG_DWORD /d 1 /f & start ms-cxh:localonly)"

# Seconds to wait after the board powers on before typing. You plug in at the
# network screen (OOBE already loaded), so this only needs to cover Windows
# enumerating the USB keyboard. 6s is a comfortable margin.
STARTUP_DELAY = 6

# Seconds to wait after Shift+F10 for the command prompt window to appear.
CMD_OPEN_DELAY = 3.0

# After Shift+F10 opens cmd, the board waits this many seconds while the pixel
# alternates PURPLE/GREEN. That is your cue to CLICK the cmd window so it has
# keyboard focus. When the window ends, the board types the command. Raise it if
# you need more time to click.
CLICK_WINDOW = 5

# Only let the command do anything if the prompt is the OOBE account
# (defaultuser0). Protects against firing on a normal desktop.
REQUIRE_OOBE_USER = True

# Which bypass method to type:
#   "reboot" (default) = run BypassNRO.cmd if present, else set the BypassNRO
#            registry flag; then the PC reboots to a local-account OOBE.
#   "dialog"           = open the local-account dialog directly with
#            ms-cxh:localonly (no reboot). Use on builds where the reboot
#            methods are patched out but the dialog still works.
METHOD = "reboot"
