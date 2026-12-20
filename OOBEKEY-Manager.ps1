# OOBEKEY-Manager.ps1
# Safe manager for the OOBEKEY stick. It talks to the board's firmware "manager
# mode" over the USB serial console, so the board NEVER types on this PC.
#
# How it works: the firmware listens for a handshake for a few seconds at
# power-on (pixel CYAN). This tool sends that handshake the moment the board's
# serial port appears, so the board drops into manager mode instead of running
# the keyboard payload.
#
# USE IT LIKE THIS:
#   1. Run this tool FIRST (double-click "OOBEKEY Manager.cmd").
#   2. THEN plug the board in (or replug it) when prompted.
# If you plug the board in before starting this tool, it may fire its payload.

$ErrorActionPreference = 'Stop'
$HANDSHAKE = 'OOBEKEY-MGR'

function Say($m, $c = 'White') { Write-Host $m -ForegroundColor $c }
function Line { Say ('-' * 60) 'DarkGray' }

function Get-BoardPort {
    $p = Get-CimInstance Win32_SerialPort -ErrorAction SilentlyContinue |
         Where-Object { $_.PNPDeviceID -match 'VID_239A' } |
         Select-Object -First 1
    if ($p) { return $p.DeviceID }
    return $null
}

function Open-Port($port) {
    $sp = New-Object System.IO.Ports.SerialPort $port, 115200, None, 8, One
    $sp.ReadTimeout = 400; $sp.WriteTimeout = 1000
    $sp.DtrEnable = $true; $sp.RtsEnable = $true
    $sp.NewLine = "`n"
    $sp.Open()
    return $sp
}

# Read whatever serial lines are available within a time budget.
function Read-Lines($sp, $seconds) {
    $out = New-Object System.Collections.Generic.List[string]
    $end = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $end) {
        try { $out.Add($sp.ReadLine().Trim()) } catch { }
    }
    return $out
}

# Send a manager command and collect the reply lines.
function Send-Cmd($sp, $cmd, $seconds = 2) {
    $sp.WriteLine($cmd)
    return Read-Lines $sp $seconds
}

Clear-Host
Line; Say '  OOBEKEY Manager (safe, serial-only)' 'Cyan'; Line
Say ''
Say 'This tool must be running BEFORE you plug the board in.' 'Yellow'
Say 'It catches the board during its CYAN listening window so it goes into'
Say 'manager mode and does NOT type on this PC.'
Say ''

# If a board is already connected, we still try (replug recommended for a clean catch).
$port = Get-BoardPort
if ($port) {
    Say "A board is already connected on $port." 'Yellow'
    Say 'For a reliable catch, UNPLUG it now, then press Enter and replug when told.'
    Read-Host 'Press Enter when unplugged'
    $port = $null
}

Say 'Waiting for the board... plug it in now.' 'Cyan'
$deadline = (Get-Date).AddSeconds(90)
while (-not $port -and (Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 300
    $port = Get-BoardPort
}
if (-not $port) { Say 'No board detected within 90s.' 'Red'; Read-Host 'Press Enter to exit'; exit 1 }

Say "Board appeared on $port - sending handshake..." 'Green'

# Open ASAP and hammer the handshake through the board's listen window.
$sp = $null
for ($t = 0; $t -lt 10 -and -not $sp; $t++) {
    try { $sp = Open-Port $port } catch { Start-Sleep -Milliseconds 300 }
}
if (-not $sp) { Say "Could not open $port." 'Red'; Read-Host 'Press Enter to exit'; exit 1 }

$entered = $false
$end = (Get-Date).AddSeconds(8)
while ((Get-Date) -lt $end -and -not $entered) {
    try { $sp.WriteLine($HANDSHAKE) } catch { }
    Start-Sleep -Milliseconds 200
    try {
        while ($true) {
            $ln = $sp.ReadLine().Trim()
            if ($ln -match 'MGR-MODE ready') { $entered = $true; break }
        }
    } catch { }
}

if (-not $entered) {
    Say '' ; Say 'Did not enter manager mode in time.' 'Red'
    Say 'The board may have already started its payload. Unplug it, start this' 'Yellow'
    Say 'tool again, and replug only AFTER the tool says "Waiting for the board".' 'Yellow'
    $sp.Close(); Read-Host 'Press Enter to exit'; exit 1
}

Say '' ; Say 'Manager mode active - the board will not type.' 'Green'

try {
    # Show initial status
    foreach ($l in (Send-Cmd $sp 'STATUS' 2)) { if ($l -match '^MGR-STATUS') { Say ('  ' + ($l -replace '^MGR-STATUS ', '')) 'Cyan' } }

    while ($true) {
        Say ''
        Line
        Say 'Options:' 'Cyan'
        Say '  1  Show full config (with explanations)'
        Say '  2  Show status (quick summary)'
        Say '  3  Change keyboard layout (how-to)'
        Say '  4  Factory reset (re-flash) - how-to'
        Say '  Q  Quit (board resumes normal use on next power-up)'
        $ch = (Read-Host 'Choose').Trim().ToUpper()
        switch ($ch) {
            '1' {
                $lines = Send-Cmd $sp 'CONFIG' 3
                $show = $false
                foreach ($l in $lines) {
                    if ($l -match 'MGR-CONFIG-BEGIN') { $show = $true; continue }
                    if ($l -match 'MGR-CONFIG-END') { $show = $false; continue }
                    if ($show) { Say ('  ' + $l) }
                }
            }
            '2' {
                foreach ($l in (Send-Cmd $sp 'STATUS' 2)) { if ($l -match '^MGR-STATUS') { Say ('  ' + ($l -replace '^MGR-STATUS ', '')) 'Cyan' } }
            }
            '3' {
                # Show current layout, then explain how to change it by editing
                # config.py on the OOBEKEY drive (the board can't rewrite itself
                # while plugged into a PC, so the user edits the file directly).
                $cur = '?'
                foreach ($l in (Send-Cmd $sp 'STATUS' 2)) {
                    if ($l -match 'layout=(\S+)') { $cur = $Matches[1] }
                }
                Say ''
                Say "Current keyboard layout: $cur" 'Cyan'
                Say 'Valid codes (must match the target PC''s OOBE keyboard):'
                Say '  UK (tested), US, DE, FR, ES, IT, BR, DA, SW, PO, CZ, HU, TR'
                Say ''
                Say 'To change it:' 'Yellow'
                $drive = (Get-Volume -ErrorAction SilentlyContinue | Where-Object { $_.FileSystemLabel -in 'OOBEKEY','CIRCUITPY' -and $_.DriveLetter } | Select-Object -First 1)
                if ($drive) { Say "  1. Open  $($drive.DriveLetter):\config.py  in Notepad." }
                else        { Say '  1. Open config.py on the OOBEKEY drive in Notepad.' }
                Say '  2. Change the line  LAYOUT = "..."  to your code (e.g. LAYOUT = "DE").'
                Say '  3. Save, then unplug the board. The new layout applies next power-up.'
                Read-Host 'Press Enter to continue'
            }
            '4' {
                Say 'Factory reset is done by re-flashing (the board cannot rewrite' 'Yellow'
                Say 'itself while plugged into a PC). Steps:' 'Yellow'
                Say '  1. Quit this tool (Q) and unplug the board.'
                Say '  2. Hold the BOOT button and plug it back in -> an RPI-RP2 drive appears.'
                Say '  3. Run "Flash OOBE Drive.cmd" to reinstall a clean copy.'
                [void](Send-Cmd $sp 'RESET' 1)  # board prints the same guidance
                Read-Host 'Press Enter to continue'
            }
            'Q' {
                [void](Send-Cmd $sp 'EXIT' 1)
                break
            }
            default { Say 'Unknown option.' 'Yellow' }
        }
    }
}
finally {
    if ($sp.IsOpen) { $sp.Close() }
}

Say ''
Say 'Done. Unplug the board. It resumes normal (payload) behaviour next power-up.' 'Green'
Read-Host 'Press Enter to close'
