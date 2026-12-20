# Windows 11 OOBE local-account stick for the nologo RP2040-USB board,
# running CircuitPython.
#
# Plugged into a Windows 11 PC at first-time setup (OOBE), when armed it:
#   1. waits STARTUP_DELAY, then presses Shift+F10 to open a command prompt
#   2. shows a PURPLE/GREEN "click window" (CLICK_WINDOW s) so you can click the
#      cmd window to give it keyboard focus
#   3. types one guarded command (see METHOD) and presses Enter
#
# METHOD = "reboot" (default): run BypassNRO.cmd if present, else set the
#   BypassNRO registry flag; then the PC reboots to the local-account OOBE path.
# METHOD = "dialog": types start ms-cxh:localonly (no reboot) instead.
#
# Status feedback uses the onboard WS2812 NeoPixel on GPIO22 (schematic net
# "NEOPIX", RGB byte order). Diagnostics also print to the USB serial console.
#
# LED meaning:
#   solid blue                   idle / disarmed
#   solid yellow                 armed, waiting out STARTUP_DELAY
#   PURPLE/GREEN alternating     CLICK WINDOW: click the cmd window now
#   yellow flicker               typing the command
#   5 green flashes + solid green   all keystrokes were sent
#   solid red                    a keystroke failed, an error occurred, or no
#                                HID keyboard was found

import time
import board
import supervisor
import usb_hid

import config

# Command typed into the OOBE cmd prompt. Three fallback methods, in order:
#   1. Run BypassNRO.cmd if the file exists (sets the OOBE bypass flag, reboots).
#   2. Else try the local-account dialog directly: start ms-cxh:localonly
#      (no reboot; works on builds where the dialog handler is still present).
#   3. Else set the BypassNRO registry flag directly and reboot (covers builds
#      where the .cmd file was removed but the flag still works).
#
# Paths have no spaces, so quotes are dropped to avoid the layout-fragile " key.
# Special chars used: % \ : & ( ) | - which the selected layout handles.
NRO = r"%SystemRoot%\System32\oobe\BypassNRO.cmd"
REGFLAG = (
    r"reg add HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE "
    r"/v BypassNRO /t REG_DWORD /d 1 /f & shutdown /r /t 0"
)
# If BypassNRO.cmd exists, run it (reboots). Otherwise fall back to the
# registry flag + reboot, which reaches the same local-account OOBE path and
# works headless. The ms-cxh:localonly dialog is available as a separate mode
# (config METHOD = "dialog") for when you prefer the no-reboot dialog.
BYPASS_REBOOT = "if exist " + NRO + " (" + NRO + ") else (" + REGFLAG + ")"
BYPASS_DIALOG = "start ms-cxh:localonly"
OOBE_GUARD = r"whoami | findstr /i defaultuser0 >nul && "

# Status colors (R, G, B), dimmed. Each can be overridden in config.py (e.g.
# BLUE = (0, 0, 60)); the Manager tool can set these.
OFF = (0, 0, 0)
BLUE = getattr(config, "BLUE", (0, 0, 40))
YELLOW = getattr(config, "YELLOW", (40, 30, 0))
GREEN = getattr(config, "GREEN", (0, 40, 0))
RED = getattr(config, "RED", (50, 0, 0))
PURPLE = getattr(config, "PURPLE", (30, 0, 40))
CYAN = getattr(config, "CYAN", (0, 40, 40))   # "listening for manager" window

# The Manager tool sends this line over the serial console right after plug-in.
# If the board sees it during the listen window, it enters manager mode and does
# NOT type anything.
HANDSHAKE = "OOBEKEY-MGR"


def make_pixel():
    try:
        import neopixel
        pin = getattr(board, "NEOPIXEL", None) or board.GP22
        # This board's WS2812 uses RGB byte order, not the library's GRB default,
        # so without pixel_order="RGB" the red/green channels come out swapped.
        order = getattr(config, "PIXEL_ORDER", "RGB")
        return neopixel.NeoPixel(pin, 1, brightness=1.0, auto_write=True,
                                 pixel_order=order)
    except Exception as e:
        print("no NeoPixel:", e)
        return None


def set_color(px, color):
    if px is not None:
        px[0] = color


def flash(px, color, times, on=0.1, off=0.1):
    for _ in range(times):
        set_color(px, color)
        time.sleep(on)
        set_color(px, OFF)
        time.sleep(off)


class Sender:
    """Wraps HID sends, retrying transient USB stalls and tracking whether every
    send ultimately succeeded. If any send fails after all retries, ok -> False."""

    def __init__(self, kbd, layout, px=None):
        self.kbd = kbd
        self.layout = layout
        self.px = px
        self.ok = True

    def _retry(self, fn, *args):
        for attempt in range(5):
            try:
                fn(*args)
                return True
            except Exception as e:
                print("HID retry", attempt, repr(e))
                time.sleep(0.3)
        self.ok = False
        return False

    def keys(self, *codes):
        return self._retry(self.kbd.send, *codes)

    def text(self, s):
        # Type in small chunks so a stall affects only a chunk, not the whole
        # line. Pulse the pixel yellow/off per chunk so the LED shows activity
        # like a drive-access light.
        toggle = False
        for i in range(0, len(s), 6):
            self._retry(self.layout.write, s[i : i + 6])
            toggle = not toggle
            set_color(self.px, YELLOW if toggle else OFF)
            time.sleep(0.03)
        set_color(self.px, YELLOW)


REACHED_SUCCESS = False


def success(px):
    global REACHED_SUCCESS
    REACHED_SUCCESS = True
    print("SUCCESS: all keystrokes delivered")
    flash(px, GREEN, 5, 0.08, 0.08)   # 5 green flashes
    set_color(px, GREEN)              # then stay solid green


def failure(px, why):
    print("FAILURE:", why)
    set_color(px, RED)                # stay solid red


def read_line_nonblocking():
    # Read a line from the serial console if bytes are waiting, else "".
    import sys
    if supervisor.runtime.serial_bytes_available:
        try:
            return sys.stdin.readline().strip()
        except Exception:
            return ""
    return ""


def listen_for_manager(px, seconds):
    # During this window the pixel is CYAN. If the Manager's handshake line
    # arrives on the serial console, return True (-> enter manager mode, no
    # typing). Otherwise return False after `seconds` and the payload proceeds.
    set_color(px, CYAN)
    print("listening for manager handshake for", seconds, "s")
    t_end = time.monotonic() + seconds
    buf = ""
    while time.monotonic() < t_end:
        if supervisor.runtime.serial_bytes_available:
            line = read_line_nonblocking()
            if HANDSHAKE in line or HANDSHAKE in buf + line:
                return True
            buf = line
        time.sleep(0.05)
    return False


def manager_mode(px):
    # Safe mode: NO keystrokes are ever sent here. Prints status and accepts
    # simple serial commands. Pixel is CYAN (steady) to show manager mode.
    import sys
    set_color(px, CYAN)
    print("MGR-MODE ready")
    print("MGR-STATUS layout=%s method=%s startup=%s click=%s" % (
        getattr(config, "LAYOUT", "US"),
        getattr(config, "METHOD", "reboot"),
        getattr(config, "STARTUP_DELAY", 6),
        getattr(config, "CLICK_WINDOW", 5),
    ))
    print("MGR-CMDS: STATUS | CONFIG | RESET | EXIT")
    while True:
        line = ""
        if supervisor.runtime.serial_bytes_available:
            try:
                line = sys.stdin.readline().strip()
            except Exception:
                line = ""
        if not line:
            time.sleep(0.05)
            continue
        cmd = line.upper()
        if cmd == "STATUS":
            print("MGR-STATUS layout=%s method=%s startup=%s click=%s" % (
                getattr(config, "LAYOUT", "US"),
                getattr(config, "METHOD", "reboot"),
                getattr(config, "STARTUP_DELAY", 6),
                getattr(config, "CLICK_WINDOW", 5),
            ))
        elif cmd == "CONFIG":
            try:
                print("MGR-CONFIG-BEGIN")
                print(open("config.py").read())
                print("MGR-CONFIG-END")
            except Exception as e:
                print("MGR-ERR", e)
        elif cmd == "RESET":
            # CircuitPython cannot rewrite its own filesystem while the host has
            # the USB drive mounted ("Cannot remount when visible via USB"), so a
            # true in-place factory reset is not possible here. Direct the user
            # to the reliable path: re-flash via BOOTSEL with the Flasher tool.
            print("MGR-RESET-INFO Factory reset is done by re-flashing:")
            print("MGR-RESET-INFO 1) unplug, hold BOOT, replug -> RPI-RP2 drive")
            print("MGR-RESET-INFO 2) run Flash OOBE Drive.cmd to reinstall clean")
        elif cmd == "EXIT":
            print("MGR-BYE")
            return
        else:
            print("MGR-UNKNOWN", cmd)


def main():
    px = make_pixel()
    set_color(px, BLUE)

    print("=== OOBE injector ===")
    print("run_reason:", supervisor.runtime.run_reason)
    print("ARMED:", config.ARMED, "TEST_MODE:", getattr(config, "TEST_MODE", False))
    print("hid devices:", len(usb_hid.devices))

    if len(usb_hid.devices) == 0:
        failure(px, "no HID keyboard (check boot.py)")
        return

    from adafruit_hid.keyboard import Keyboard
    from adafruit_hid.keycode import Keycode

    kbd = Keyboard(usb_hid.devices)

    # Map a LAYOUT code to its CircuitPython layout module. One firmware, many
    # layouts. US is built into adafruit_hid; the rest are Neradoc's win_* libs
    # shipped in lib/. Only UK is fully tested end-to-end (see README).
    layout_name = getattr(config, "LAYOUT", "US").upper()
    layout_modules = {
        "UK": "keyboard_layout_win_uk",
        "DE": "keyboard_layout_win_de",
        "FR": "keyboard_layout_win_fr",
        "ES": "keyboard_layout_win_es",
        "IT": "keyboard_layout_win_it",
        "BR": "keyboard_layout_win_br",
        "DA": "keyboard_layout_win_da",
        "SW": "keyboard_layout_win_sw",
        "PO": "keyboard_layout_win_po",
        "CZ": "keyboard_layout_win_cz",
        "HU": "keyboard_layout_win_hu",
        "TR": "keyboard_layout_win_tr",
    }
    try:
        if layout_name == "US":
            from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS as KLayout
        else:
            mod = __import__(layout_modules[layout_name])
            KLayout = mod.KeyboardLayout
    except (KeyError, ImportError) as e:
        print("unknown/missing LAYOUT", layout_name, "->", repr(e), "- falling back to US")
        from adafruit_hid.keyboard_layout_us import KeyboardLayoutUS as KLayout
        layout_name = "US (fallback)"
    layout = KLayout(kbd)
    print("keyboard ready, layout:", layout_name)

    if not config.ARMED:
        print("disarmed: ARMED is False.")
        set_color(px, BLUE)
        return

    # Manager handshake window (CYAN). If a PC running the Manager tool sends the
    # handshake now, enter safe manager mode and never type. Otherwise fall
    # through to the normal payload. This is how the stick is inspected/reset
    # safely without arm/disarm toggling.
    listen = getattr(config, "MANAGER_LISTEN", 3)
    if listen > 0 and listen_for_manager(px, listen):
        manager_mode(px)
        return

    set_color(px, YELLOW)
    print("waiting STARTUP_DELAY =", config.STARTUP_DELAY, "s")
    time.sleep(config.STARTUP_DELAY)

    s = Sender(kbd, layout, px)

    if getattr(config, "TEST_MODE", False):
        print("TEST_MODE: typing marker")
        s.text(config.TEST_MARKER)
        s.keys(Keycode.ENTER)
        if s.ok:
            success(px)
        else:
            failure(px, "a keystroke failed in TEST_MODE")
        return

    print("sending Shift+F10")
    s.keys(Keycode.SHIFT, Keycode.F10)
    time.sleep(config.CMD_OPEN_DELAY)

    # Click window: the OOBE cmd window opens WITHOUT keyboard focus on some
    # machines, so typed keys miss it. Instead of guessing with Alt+Tab, give
    # the user a window to CLICK the cmd window. The pixel alternates
    # purple/green during this time as the "click now" cue. Then typing starts.
    click_window = getattr(config, "CLICK_WINDOW", 5)
    print("click the cmd window now; waiting", click_window, "s")
    t_end = time.monotonic() + click_window
    toggle = False
    while time.monotonic() < t_end:
        set_color(px, PURPLE if toggle else GREEN)
        toggle = not toggle
        time.sleep(0.25)

    s.keys(Keycode.ESCAPE)   # clear any QuickEdit mark-mode selection
    time.sleep(0.3)
    set_color(px, YELLOW)

    method = getattr(config, "METHOD", "reboot").lower()
    body = BYPASS_DIALOG if method == "dialog" else BYPASS_REBOOT
    line = (OOBE_GUARD if config.REQUIRE_OOBE_USER else "") + "(" + body + ")"
    print("typing command, method:", method)
    s.text(line)

    # Signal result from the TYPING outcome, BEFORE pressing Enter. The reboot
    # method cuts USB power the instant Enter runs, so a HID error on/after Enter
    # is expected (the PC is restarting) and must NOT be shown as failure.
    if s.ok:
        success(px)
    else:
        failure(px, "one or more keystrokes could not be delivered")
        return  # don't press Enter if the line wasn't typed cleanly

    time.sleep(0.2)
    try:
        kbd.send(Keycode.ENTER)   # may fail as the PC reboots; that's fine
    except Exception as e:
        print("Enter send failed (expected if rebooting):", repr(e))
    print("command sent")


try:
    main()
except Exception as e:
    print("EXCEPTION:", repr(e))
    # Only go red if we had NOT already signalled success. After success the
    # reboot method tears down USB, which can raise here; that is not a failure.
    if not REACHED_SUCCESS:
        try:
            import neopixel
            neopixel.NeoPixel(board.GP22, 1, brightness=1.0)[0] = RED
        except Exception:
            pass
    raise
