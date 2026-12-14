@echo off
setlocal
chcp 65001 >nul
title BookMaker - Ketab OCR
set "MODE=cpu"
if not exist "%~dp0mode.txt" goto missing
findstr /x "gpu" "%~dp0mode.txt" >nul && set "MODE=gpu"
set "PY=%~dp0.venv-%MODE%\Scripts\python.exe"
if not exist "%PY%" goto missing
"%PY%" -I -u -X utf8 "%~dp0bookmaker.py" --%MODE% %1
pause
exit /b
:missing
echo Please run Setup.cmd first.
pause
exit /b 1
