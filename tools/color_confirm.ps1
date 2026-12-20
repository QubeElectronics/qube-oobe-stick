param([string]$Port="COM9")
$sp = New-Object System.IO.Ports.SerialPort $Port,115200,None,8,One
$sp.ReadTimeout=800; $sp.WriteTimeout=800; $sp.DtrEnable=$true; $sp.RtsEnable=$true
try {
  $sp.Open(); Start-Sleep -Milliseconds 400
  $sp.Write([char]3); Start-Sleep -Milliseconds 600
  $sp.Write([char]5); Start-Sleep -Milliseconds 400
  $code = @"
import board, neopixel, time
px = neopixel.NeoPixel(board.GP22, 1, brightness=1.0, auto_write=True, pixel_order="RGB")
seq = [("BLUE",(0,0,40)),("YELLOW",(40,30,0)),("PURPLE",(30,0,40)),("GREEN",(0,40,0)),("RED",(50,0,0))]
for name,c in seq:
    print("NOW:", name)
    px[0]=c
    time.sleep(2.5)
px[0]=(0,0,0)
print("CONFIRM_DONE")
"@
  $sp.Write($code); Start-Sleep -Milliseconds 400
  $sp.Write([char]4)
  $end=(Get-Date).AddSeconds(16)
  while((Get-Date) -lt $end){ try{ $l=$sp.ReadLine(); if($l -match 'NOW:|CONFIRM'){ Write-Host $l } }catch{} }
} finally { if($sp.IsOpen){ $sp.Close() } }
