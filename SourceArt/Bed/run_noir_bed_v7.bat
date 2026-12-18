@echo off
rem usage: run_noir_bed_v7.bat <out_dir> <frames>   (set NOIRBED_EEVEE=1 first for the Eevee noir renders)
if not exist "%~1" mkdir "%~1"
"D:\Blender 5.1.2\blender.exe" -b --factory-startup --python "%~dp0noir_bed_v7.py" -- "%~1" %2 > "%~1\log.txt" 2>&1



