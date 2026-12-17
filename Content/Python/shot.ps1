param([string]$name, [string]$loc, [string]$rot, [double]$settle = 2.5)
# HighResShot 1600x900 from loc "x,y,z" and rot "roll,pitch,yaw" to Saved/Screenshots/WindowsEditor/<name>.png.
# The camera is placed first and the view gets $settle seconds to adapt before the shot: shots taken right after a
# camera cut came out overexposed, with auto exposure and fog history still catching up (17 Dec).
$spec = '{"name":"' + $name + '","loc":[' + $loc + '],"rot":[' + $rot + ']}'
Set-Content -Path "D:\Projects\BED\FUCK\Hiat\Saved\hiat_shot_spec.json" -Value $spec -Encoding ascii
$f = "D:\Projects\BED\FUCK\Hiat\Saved\Screenshots\WindowsEditor\$name.png"
if (Test-Path $f) { Remove-Item $f }
if ($settle -gt 0) {
  $j = Start-Job { python "D:\Projects\BED\FUCK\Hiat\Content\Python\hiat_remote.py" "D:\Projects\BED\FUCK\Hiat\Content\Python\hiat_shot_cam.py" }
  Wait-Job $j -Timeout 30 | Out-Null; Receive-Job $j | Out-Null
  Start-Sleep -Milliseconds ([int]($settle * 1000))
}
$j = Start-Job { python "D:\Projects\BED\FUCK\Hiat\Content\Python\hiat_remote.py" "D:\Projects\BED\FUCK\Hiat\Content\Python\hiat_shot2.py" }
Wait-Job $j -Timeout 60 | Out-Null; Receive-Job $j | Out-Null
$t = 0; while (-not (Test-Path $f) -and $t -lt 40) { Start-Sleep -Milliseconds 500; $t++ }
Start-Sleep -Seconds 1
if (Test-Path $f) { "OK $f" } else { "MISSING $f" }