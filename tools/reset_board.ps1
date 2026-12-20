param([string]$Port="COM9")
$sp = New-Object System.IO.Ports.SerialPort $Port,115200,None,8,One
$sp.ReadTimeout=800; $sp.WriteTimeout=800; $sp.DtrEnable=$true; $sp.RtsEnable=$true
try {
  $sp.Open(); Start-Sleep -Milliseconds 300
  $sp.Write([char]3); Start-Sleep -Milliseconds 500   # Ctrl-C to REPL
  $sp.WriteLine("import microcontroller"); Start-Sleep -Milliseconds 200
  $sp.WriteLine("microcontroller.reset()"); Start-Sleep -Milliseconds 500
  "reset sent"
} finally { if($sp.IsOpen){ $sp.Close() } }
