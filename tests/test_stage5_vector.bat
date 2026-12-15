@echo off
cd /d "%~dp0.."
py src/assembler.py -i programs/vector_sgn.yaml -o vector_sgn.bin
py src/interpreter.py -i vector_sgn.bin -o dump.xml -r 40:45
type dump.xml
pause
