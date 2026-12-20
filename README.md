# Windows 11 OOBE local-account stick (RP2040)

A plug-and-go USB stick, built from a nologo "RP2040-USB" board running
CircuitPython, that acts as a USB keyboard. Plug it into a Windows 11 PC sitting
at first-time setup (OOBE) and it types the command that removes the network /
Microsoft-account wall, so you can create a local account.

Status: VERIFIED WORKING on real hardware (a physical laptop at OOBE), on both
en-US and en-GB Windows 11 26H2.

Scope: the stick gets you TO Windows' local-account path. It does NOT fill in a
username or password, you create the account yourself. It just removes the wall
that blocks the offline/local option.

## Download (no build tools needed)

Grab the ready-made flasher from the **[Releases](../../releases/latest)** page:
download `OOBE-Stick-Flasher-vX.Y.zip`, unzip it, plug in an RP2040-USB board,
and double-click `Flash OOBE Drive.cmd`. See `README-FIRST.txt` inside the zip.

## The board

Built on a nologo "RP2040-USB" board (RP2040 with an onboard USB-A male plug, so
it plugs straight into a PC with no cable):

![nologo RP2040-USB board](images/rp2040-board.png)

## Build one in 3 steps

1. Get a nologo "RP2040-USB" board (or a compatible RP2040 with a WS2812
   NeoPixel on GP22).
2. On a Windows PC, plug the board in and double-click `Flash OOBE Drive.cmd`.
   It flashes CircuitPython and copies the firmware from `payload/`. Wait for
   "SUCCESS".
3. Check `payload/config.py`: `LAYOUT` ("UK"/"US") must match the target PC's
   OOBE keyboard layout. Re-run the flasher if you change anything.

## How to use it at OOBE

1. At Windows 11 setup, choose your region and keyboard. (On an en-GB image UK
   is already the default; on a US image pick United Kingdom, or set
   `LAYOUT = "US"` in config.)
2. Reach the "Let's connect you to a network" screen.
3. Plug the stick in.
4. When the LED alternates PURPLE/GREEN, click the black Command Prompt window
   once (this gives it keyboard focus).
5. The stick types the bypass and presses Enter. The PC reboots (or opens the
   local-account dialog) and you can finish with a local account.
6. Unplug the stick.

## Hardware

- Board: nologo "RP2040-USB" (RP2040, 2MB flash, onboard USB-A male plug).
- Status light: a single WS2812 NeoPixel on GPIO22 (schematic net "NEOPIX").
  There is NO plain LED; `board.LED` does not exist. The pixel is RGB byte order
  (not GRB), set via `PIXEL_ORDER = "RGB"` or red/green come out swapped.
- Buttons: SW1 = BOOT/BOOTSEL, SW2 = RESET. NOTE: BOOT is wired to the flash
  chip-select (QSPI_SS), not a GPIO, so it cannot be read as a button from
  CircuitPython without crashing the board. Do not use it as a trigger.
- Serial console (REPL) appears as a COM port for diagnostics.

Board schematic (shows the NeoPixel on GP22 / net "NEOPIX" and the BOOT/RESET
wiring): [images/rp2040-schematic.png](images/rp2040-schematic.png)

## What it does (flow)

The stick is always armed (single-purpose, no mode to forget). On power-up:

0. MANAGER LISTEN (solid cyan, `MANAGER_LISTEN` seconds): if a PC running the
   Manager tool sends the handshake now, the board enters safe manager mode and
   never types (see "Manager tool"). Otherwise it continues:
1. Waits `STARTUP_DELAY` seconds (solid yellow).
2. Sends `Shift+F10` to open the OOBE command prompt.
3. CLICK WINDOW: the pixel alternates PURPLE/GREEN for `CLICK_WINDOW` seconds.
   During this time you click the cmd window so it has keyboard focus. (The OOBE
   cmd window often opens without focus, and a blind USB keyboard cannot win
   that race, so the user gives it focus with one click.)
4. Sends `Esc` (clears any QuickEdit mark-mode selection).
5. Types one guarded command (under the chosen keyboard layout).
6. Pixel flickers yellow while typing (activity light).
7. Flashes green 5x then solid green, then presses Enter.

The guard (`whoami | findstr /i defaultuser0`) means the command only acts when
run as the OOBE account, so it is inert on a normal desktop.

### Bypass methods (config `METHOD`)

- `METHOD = "reboot"` (default):
  - If `%SystemRoot%\System32\oobe\BypassNRO.cmd` exists, run it.
  - Else set the flag directly:
    `reg add HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\OOBE /v BypassNRO
    /t REG_DWORD /d 1 /f` then `shutdown /r /t 0`.
  - Either way the PC reboots to an OOBE offering "I don't have internet" /
    local account.
- `METHOD = "dialog"`:
  - Types `start ms-cxh:localonly`, opening the local-account dialog directly
    with no reboot. Use on builds where the reboot methods are patched out but
    the dialog handler still works.

Three fallbacks total (BypassNRO.cmd, registry flag, ms-cxh dialog) so the stick
keeps working as Microsoft removes individual methods over time. No single
Windows version is guaranteed; it works as long as at least one method survives
on that machine's patch level.

## Keyboard layout support

The command contains symbols (`\ : | & ( )`) whose key positions differ between
layouts, so `LAYOUT` in `config.py` MUST match the target PC's OOBE keyboard or
the command types wrong and fails. Set it to one of:

| Code | Layout                     | Status                                    |
|------|----------------------------|-------------------------------------------|
| `UK` | English (United Kingdom)   | TESTED end-to-end on real hardware        |
| `US` | English (United States)    | command + layout logic verified; no full-OOBE run |
| `DE` | German                     | included, UNTESTED                        |
| `FR` | French                     | included, UNTESTED                        |
| `ES` | Spanish                    | included, UNTESTED                        |
| `IT` | Italian                    | included, UNTESTED                        |
| `BR` | Portuguese (Brazil)        | included, UNTESTED                        |
| `DA` | Danish                     | included, UNTESTED                        |
| `SW` | Swedish                    | included, UNTESTED                        |
| `PO` | Polish                     | included, UNTESTED                        |
| `CZ` | Czech                      | included, UNTESTED                        |
| `HU` | Hungarian                  | included, UNTESTED                        |
| `TR` | Turkish                    | included, UNTESTED                        |

"UNTESTED" means the layout library is bundled and should produce the right
symbols, but nobody has confirmed a full OOBE run on that layout. If you try one,
please open an issue with the result so the status can be updated. If `LAYOUT` is
set to something unknown, the firmware falls back to US.

Non-Latin layouts (Cyrillic, Greek, Arabic, etc.) are NOT supported, the command
is ASCII and those layouts cannot type it directly.

## LED status (onboard NeoPixel, GP22, RGB order)

- solid cyan                   MANAGER LISTEN window (send handshake to manage)
- solid blue                   startup / nothing to do
- solid yellow                 waiting out STARTUP_DELAY
- PURPLE/GREEN alternating     CLICK WINDOW: click the cmd window now
- yellow flicker               typing the command (activity)
- 5 green flashes + SOLID GREEN   all keystrokes were sent
- SOLID RED                    a keystroke could not be sent, an error occurred,
                               or no HID keyboard was found. Replug to retry.

Note: green means the board SENT the keystrokes without a USB error. A blind USB
keyboard gets no confirmation they landed; clicking the cmd window during the
purple/green window is what makes them land. The real proof of success is the PC
continuing to the local-account path.

## Configuration (payload/config.py)

- `LAYOUT` ("UK"/"US"/...): must match the target PC's OOBE keyboard, or symbols
  like `\ : | @` type wrong. (This was a real bug: US layout mangles UK symbols.)
  See the layout table above.
- `PIXEL_ORDER` ("RGB"): this board's WS2812 byte order. Leave as RGB.
- `MANAGER_LISTEN` (3s): cyan window to catch the Manager handshake at power-on.
  Set 0 to disable the handshake.
- `STARTUP_DELAY` (6s): wait after the listen window before Shift+F10.
- `CMD_OPEN_DELAY` (3s): wait for the cmd window after Shift+F10.
- `CLICK_WINDOW` (5s): purple/green window for you to click the cmd window.
- `METHOD` ("reboot"/"dialog"): bypass method (see above).
- `REQUIRE_OOBE_USER` (True): the defaultuser0 guard. Leave on.
- `ARMED` (True): the stick is meant to stay armed (single-purpose). Setting
  False makes it do nothing; prefer using the Manager tool for safe handling
  rather than toggling this, so you never forget to turn it back on.
- `TEST_MODE` (False): see "Safe self-test" below.

## Safe self-test (no command, into Notepad)

Before trusting it at a real OOBE, prove the keystrokes and layout on your own PC:

1. Set `TEST_MODE = True` in `config.py` (edit it on the OOBEKEY drive, or
   re-flash).
2. Open Notepad and click into it.
3. Replug the board. It types `TEST_MARKER` where the cursor is and runs no
   command. Check every character is correct (especially `\ : | & ( )`).

To disable entirely: `ARMED = False`.

## Making more / re-flashing

- `Flash OOBE Drive.cmd` (double-click) does everything: flashes CircuitPython if
  the board is in bootloader mode, copies the firmware + libraries from
  `payload/`, and verifies. For a clean re-flash of an existing board, hold the
  BOOT button while plugging it in (gives the RPI-RP2 bootloader drive), then run
  the flasher.
- Manual: copy `payload/circuitpython.uf2` to the RPI-RP2 drive, then copy
  `payload/*.py` and `payload/lib/` onto the resulting board drive.

**IMPORTANT when (re)flashing or configuring on a normal PC:**
An ARMED stick types as soon as it is plugged in. On a normal running desktop
(not OOBE) that means it opens a cmd window and sends keystrokes into whatever
window has focus, which can trigger random actions. When you plug it into your
own PC to flash or reconfigure:
  - Best: use the Manager tool (start it FIRST, then plug in). It catches the
    board via the serial handshake so it never types.
  - Or flash while the board is in BOOTSEL mode (hold BOOT while plugging in),
    which never runs the payload.
  - If the board does start typing, keep focus on a harmless empty window (an
    empty Notepad) until it finishes; do not click around.

## Manager tool (safe handling on a normal PC)

`OOBEKEY Manager.cmd` (double-click) lets you inspect the board on a normal PC
WITHOUT it typing. It works via a handshake: at power-on the board spends a few
seconds (solid cyan) listening on the serial console; the Manager sends the
handshake in that window, so the board enters manager mode and never runs the
keyboard payload.

The Manager is also carried ON the key itself: the flasher copies
`OOBEKEY-Manager.ps1` and `OOBEKEY Manager.cmd` to the OOBEKEY drive, so you
always have it even on a PC that does not have the repo.

USE IT IN THIS ORDER (important):
  1. Get the Manager onto the PC / ready to run. If the PC does not have it,
     plug the key in once (it will type into whatever is focused, so use an
     empty Notepad or an idle desktop), copy `OOBEKEY Manager.cmd` +
     `OOBEKEY-Manager.ps1` off the OOBEKEY drive, then unplug.
  2. Start `OOBEKEY Manager.cmd` FIRST.
  3. When it says "Waiting for the board", THEN plug the key in.
Why the dance: the stick is always armed and a USB keyboard types the instant
the PC sees it, nothing on the PC can intercept it first. The handshake only
works if the Manager is already running when you plug in. Do not leave the key
in a working PC.

Manager options:
  - Show status and full config.
  - Change keyboard layout: the Manager shows the current layout and valid
    codes, then tells you to edit `LAYOUT` in `config.py` on the OOBEKEY drive
    (the board cannot rewrite its own filesystem while plugged into a PC, so you
    edit the file directly in Notepad, which is reliable).
  - Factory reset: guided re-flash via BOOTSEL + the Flasher.

## Diagnostics (tools/)

- `readserial.ps1 -Port COM<n> -SoftReload`: reads the board's serial output and
  re-runs code.py. Shows HID device count, layout, method, and any error.
- `color_confirm.ps1 -Port COM<n>`: cycles the status colours to verify pixel
  order.
- `reset_board.ps1 -Port COM<n>`: soft-resets the board over serial.
- If the OOBEKEY drive ever reports "write protected" after lots of replugging,
  a full unplug/replug (power cycle) clears it.
- If it boots into CircuitPython "safe mode", that is from holding BOOT at
  power-on; replug without touching BOOT to exit.

## Repository layout

- `firmware/`  - editable source: `code.py`, `config.py`, `boot.py`
- `payload/`   - what the flasher deploys to the key: the CircuitPython UF2, the
  firmware, the `lib/` folder (HID, NeoPixel, layouts), and a copy of the Manager
  so the key carries its own manager. Self-contained.
- `tools/`     - serial/diagnostic helpers (PowerShell).
- `Flash OOBE Drive.cmd` / `Flash-OOBE-Drive.ps1` - the double-click flasher.
- `OOBEKEY Manager.cmd` / `OOBEKEY-Manager.ps1` - the safe handshake manager.

## Credits / third-party

Bundled in `payload/lib/` under the MIT License:
- CircuitPython and adafruit_hid / neopixel / adafruit_pixelbuf, (c) Adafruit.
- keyboard_layout_win_uk / keycode_win_uk, from
  Neradoc/Circuitpython_Keyboard_Layouts.

## Scope / safety

- Use only on machines you own or are authorized to set up.
- The stick is always armed. Plugged into any PC it opens a cmd window and types
  after its delay. The `defaultuser0` guard stops the command doing harm on a
  normal desktop, but it still types, so don't leave it in a working PC.
- To handle/inspect it safely on a normal PC, start the Manager tool FIRST and
  plug in during the cyan window; it then never types.
- This is a convenience tool for your own first-time setup. It is not for use on
  machines you do not control.

## License

MIT, see `LICENSE`.
