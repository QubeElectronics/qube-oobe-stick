param(
    [string]$Port = "COM9",
    [int]$Seconds = 12,
    [switch]$SoftReload  # send Ctrl-C then Ctrl-D to re-run code.py
)
$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, None, 8, One
$sp.ReadTimeout = 500
$sp.DtrEnable = $true
$sp.RtsEnable = $true
try {
    $sp.Open()
    if ($SoftReload) {
        Start-Sleep -Milliseconds 300
        $sp.Write([char]3)   # Ctrl-C: interrupt to REPL
        Start-Sleep -Milliseconds 500
        $sp.Write([char]4)   # Ctrl-D: soft reload, re-runs code.py
    }
    $end = (Get-Date).AddSeconds($Seconds)
    $sb = New-Object System.Text.StringBuilder
    while ((Get-Date) -lt $end) {
        try {
            $line = $sp.ReadLine()
            [void]$sb.AppendLine($line)
            Write-Host $line
        } catch [TimeoutException] { }
    }
}
finally {
    if ($sp.IsOpen) { $sp.Close() }
}
