@echo off
rem usage: run_noir_bed.bat <out_dir> <frames>
if not exist "%~1" mkdir "%~1"
"D:\Blender 5.1.2\blender.exe" -b --factory-startup --python "%~dp0noir_bed.py" -- "%~1" %2 > "%~1\log.txt" 2>&1
