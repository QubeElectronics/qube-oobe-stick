# Settings for the OOBE local-account injector.

# Keyboard layout of the TARGET PC at OOBE. MUST match the OOBE keyboard, or
# symbols like \ : | @ come out wrong and the command fails.
#
# Supported codes (Latin-script Windows layouts):
#   "UK" English (United Kingdom)   -- TESTED end-to-end on real hardware
#   "US" English (United States)    -- command verified, not full-OOBE tested
#   "DE" German      "FR" French    "ES" Spanish    "IT" Italian
#   "BR" Portuguese(Brazil)         "DA" Danish     "SW" Swedish
#   "PO" Polish      "CZ" Czech     "HU" Hungarian  "TR" Turkish
# All except UK are UNTESTED: the layout library is included and should produce
# the right symbols, but nobody has confirmed a full OOBE run. Please report back.
# Non-Latin layouts (Cyrillic, Greek, Arabic, etc.) are NOT supported.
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

# Seconds the board listens for the Manager tool's handshake at power-on (pixel
# CYAN) before it does anything else. If the Manager (running on the PC) sends
# the handshake in this window, the board enters safe manager mode and never
# types. Set to 0 to disable the handshake entirely.
MANAGER_LISTEN = 3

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
