@echo off
cd /d "%~dp0.."
py src/assembler.py -i programs/spec_test.yaml -o spec_test.bin -t
pause
