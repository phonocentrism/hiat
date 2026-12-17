param([string]$name, [string]$loc, [string]$rot)
$spec = '{"name":"' + $name + '","loc":[' + $loc + '],"rot":[' + $rot + ']}'
Set-Content -Path "D:\Projects\BED\FUCK\Hiat\Saved\hiat_shot_spec.json" -Value $spec -Encoding ascii
$f = "D:\Projects\BED\FUCK\Hiat\Saved\Screenshots\WindowsEditor\$name.png"
if (Test-Path $f) { Remove-Item $f }
$j = Start-Job { python "D:\Projects\BED\FUCK\Hiat\Content\Python\hiat_remote.py" "D:\Projects\BED\FUCK\Hiat\Content\Python\hiat_shot2.py" }
Wait-Job $j -Timeout 60 | Out-Null; Receive-Job $j | Out-Null
$t = 0; while (-not (Test-Path $f) -and $t -lt 40) { Start-Sleep -Milliseconds 500; $t++ }
Start-Sleep -Seconds 1
if (Test-Path $f) { "OK $f" } else { "MISSING $f" }
