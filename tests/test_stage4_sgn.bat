@echo off
cd /d "%~dp0.."
py src/assembler.py -i programs/sgn_test.yaml -o sgn_test.bin
py src/interpreter.py -i sgn_test.bin -o dump.xml -r 20:23
type dump.xml
pause
