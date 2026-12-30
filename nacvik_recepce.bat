@echo off
py -B "%~dp0form2.py" --demo
if errorlevel 1 pause
