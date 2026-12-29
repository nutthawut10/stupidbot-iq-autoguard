@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting StupidBot IQ Auto-Guard v1.0.0...
python launcher.py %*
pause
