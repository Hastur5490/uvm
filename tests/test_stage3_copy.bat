@echo off
cd /d "%~dp0.."
py src/assembler.py -i programs/copy_array.yaml -o copy_array.bin
py src/interpreter.py -i copy_array.bin -o dump.xml -r 30:44
type dump.xml
pause
