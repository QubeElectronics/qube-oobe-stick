# Flash-OOBE-Drive.ps1
# Double-click the .cmd launcher (or run this directly) to turn an RP2040-USB
# board into a Windows 11 OOBE local-account injector.
#
# It will:
#   1. Flash CircuitPython (if the board is in RPI-RP2 bootloader mode).
#   2. Copy the firmware (code.py, config.py, boot.py) and libraries to CIRCUITPY.
#   3. Verify the result.
#
# Works for a brand-new board (already in RPI-RP2 mode) or an existing
# CircuitPython board (you'll be told to enter bootloader mode).

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Payload = Join-Path $Root 'payload'
$Uf2 = Join-Path $Payload 'circuitpython.uf2'

function Say($msg, $color = 'White') { Write-Host $msg -ForegroundColor $color }
function Line { Say ('-' * 60) 'DarkGray' }

function Get-DrivesByLabel($label) {
    @(Get-Volume -ErrorAction SilentlyContinue |
        Where-Object { $_.FileSystemLabel -eq $label -and $_.DriveLetter })
}

function Get-DriveByLabel($label) {
    $all = Get-DrivesByLabel $label
    if ($all.Count -gt 1) {
        $letters = ($all | ForEach-Object { $_.DriveLetter + ':' }) -join ', '
        Say "ERROR: found more than one '$label' drive ($letters)." 'Red'
        Say "Plug in only ONE board at a time, then run this again." 'Yellow'
        Read-Host 'Press Enter to exit'
        exit 1
    }
    $all | Select-Object -First 1
}

function Wait-ForDrive($label, $timeoutSec) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        $v = Get-DriveByLabel $label
        if ($v -and (Test-Path ($v.DriveLetter + ':\'))) { return $v.DriveLetter }
        Start-Sleep -Milliseconds 700
    }
    return $null
}

Clear-Host
Line
Say '  OOBE Local-Account USB Flasher (RP2040)' 'Cyan'
Line
Say ''

# Sanity: payload present
if (-not (Test-Path $Uf2)) { Say "ERROR: payload not found next to this script ($Payload)." 'Red'; Read-Host 'Press Enter to exit'; exit 1 }

# The CircuitPython drive is CIRCUITPY on a freshly-flashed board, then this
# project's boot.py renames it to OOBEKEY on the next boot. Match either.
function Get-CpDrive {
    $d = Get-DriveByLabel 'OOBEKEY'
    if (-not $d) { $d = Get-DriveByLabel 'CIRCUITPY' }
    return $d
}
function Wait-ForCpDrive($timeoutSec) {
    $deadline = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $deadline) {
        $v = Get-CpDrive
        if ($v -and (Test-Path ($v.DriveLetter + ':\'))) { return $v.DriveLetter }
        Start-Sleep -Milliseconds 700
    }
    return $null
}

# --- Step 1: find the board ---
$rpi = Get-DriveByLabel 'RPI-RP2'
$cp  = Get-CpDrive

if (-not $rpi -and -not $cp) {
    Say 'No board detected.' 'Yellow'
    Say 'Plug in the RP2040 board now. If it is new it should appear by itself.'
    Say 'If it already runs CircuitPython, hold the BOOT button while plugging in.'
    Say ''
    $rpi = $null
    $deadline = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $deadline -and -not $rpi -and -not $cp) {
        Start-Sleep -Milliseconds 700
        $rpi = Get-DriveByLabel 'RPI-RP2'
        $cp  = Get-CpDrive
    }
}

# --- Step 2: ensure CircuitPython is present ---
if ($rpi) {
    Say "Board is in bootloader mode (RPI-RP2 on $($rpi.DriveLetter):)." 'Green'
    Say 'Flashing CircuitPython...'
    Copy-Item $Uf2 ($rpi.DriveLetter + ':\') -Force
    Say 'Waiting for the board to reboot as a CircuitPython drive...'
    $cpLetter = Wait-ForCpDrive 40
    if (-not $cpLetter) { Say 'ERROR: CircuitPython drive did not appear after flashing.' 'Red'; Read-Host 'Press Enter to exit'; exit 1 }
    Say "CircuitPython ready on ${cpLetter}:." 'Green'
}
elseif ($cp) {
    Say "Board already runs CircuitPython ($($cp.FileSystemLabel) on $($cp.DriveLetter):)." 'Green'
    Say 'Reusing it. (For a clean re-flash, exit, hold BOOT while plugging in, and re-run.)'
    $cpLetter = $cp.DriveLetter
}
else {
    Say 'ERROR: no board appeared. Try a different USB port and run again.' 'Red'
    Read-Host 'Press Enter to exit'; exit 1
}

# --- Step 3: copy firmware + libraries (retry: CIRCUITPY can briefly go read-only) ---
Say ''
Say 'Copying firmware and libraries...'
$copied = $false
for ($i = 1; $i -le 12; $i++) {
    try {
        $dst = $cpLetter + ':\'
        if (-not (Test-Path $dst)) { Start-Sleep 1; continue }
        Copy-Item (Join-Path $Payload 'code.py')   $dst -Force -ErrorAction Stop
        Copy-Item (Join-Path $Payload 'config.py') $dst -Force -ErrorAction Stop
        Copy-Item (Join-Path $Payload 'boot.py')   $dst -Force -ErrorAction Stop
        # Carry the Manager on the key itself, so it is always available.
        Copy-Item (Join-Path $Payload 'OOBEKEY-Manager.ps1')  $dst -Force -ErrorAction Stop
        Copy-Item (Join-Path $Payload 'OOBEKEY Manager.cmd')  $dst -Force -ErrorAction Stop
        if (-not (Test-Path ($dst + 'lib'))) { New-Item -ItemType Directory -Path ($dst + 'lib') | Out-Null }
        Copy-Item (Join-Path $Payload 'lib\*') ($dst + 'lib\') -Recurse -Force -ErrorAction Stop
        $copied = $true
        break
    } catch {
        Say "  attempt ${i}: drive busy/read-only, retrying..." 'DarkGray'
        Start-Sleep 2
    }
}
if (-not $copied) {
    Say 'ERROR: could not write to the board drive (write protected).' 'Red'
    Say 'Fix: unplug the board, wait 5 seconds, plug back in, then run this again.' 'Yellow'
    Read-Host 'Press Enter to exit'; exit 1
}

# --- Step 4: verify ---
Say ''
Say 'Verifying...'
$dst = $cpLetter + ':\'
$need = @('code.py','config.py','boot.py',
          'OOBEKEY-Manager.ps1','OOBEKEY Manager.cmd',
          'lib\adafruit_hid\__init__.mpy',
          'lib\neopixel.mpy','lib\adafruit_pixelbuf.mpy',
          'lib\keyboard_layout_win_uk.mpy','lib\keycode_win_uk.mpy')
$missing = @()
foreach ($f in $need) { if (-not (Test-Path ($dst + $f))) { $missing += $f } }

Line
if ($missing.Count -eq 0) {
    Say '  SUCCESS - the OOBE drive is ready.' 'Green'
    Line
    Say ''
    Say 'How to use it:' 'Cyan'
    Say '  1. At Windows 11 setup, choose your region AND keyboard (match LAYOUT).'
    Say '  2. Go to the "Let''s connect you to a network" screen.'
    Say '  3. Plug this board in and watch the onboard light.'
    Say '  4. When it alternates PURPLE/GREEN, CLICK the black Command Prompt'
    Say '     window once (this gives it keyboard focus).'
    Say '  5. It types the command: 5 green flashes + solid green = sent OK;'
    Say '     solid red = a problem (unplug, replug to retry).'
    Say ''
    Say 'Note: it is ARMED. Do not plug it into a working PC.' 'Yellow'
} else {
    Say '  INCOMPLETE - these files are missing:' 'Red'
    $missing | ForEach-Object { Say "    $_" 'Red' }
    Say '  Unplug, replug, and run again.' 'Yellow'
}
Line
Say ''
Read-Host 'Press Enter to close'
