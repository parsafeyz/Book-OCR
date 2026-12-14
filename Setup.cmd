@echo off
setlocal
cd /d "%~dp0"
echo BookMaker - Windows x64 - Python 3.12
echo 1. CPU
echo 2. NVIDIA CUDA 13 - extra download about 1.3 GB
choice /c 12 /m "Choose mode"
set "MODE=cpu"
if errorlevel 2 set "MODE=gpu"
set "ENV=.venv-%MODE%"
set "PY=%ENV%\Scripts\python.exe"
if exist "%PY%" goto packages
py -3.12 -m venv "%ENV%" || goto failed
:packages
"%PY%" -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8" || goto failed
"%PY%" -m pip install --only-binary=:all: --retries 5 --timeout 120 -r requirements.txt || goto failed
if "%MODE%"=="gpu" goto gpu
"%PY%" -m pip install --only-binary=:all: onnxruntime==1.31.0 ketab-ocr==1.3.0 || goto failed
goto model
:gpu
"%PY%" -m pip install --only-binary=:all: --timeout 180 onnxruntime-gpu==1.31.0 || goto failed
"%PY%" -m pip install --only-binary=:all: --no-deps ketab-ocr==1.3.0 || goto failed
"%PY%" -m pip install --only-binary=:all: --no-deps --require-hashes --timeout 200 -r requirements-nvidia.txt || goto failed
:model
"%PY%" -I -X utf8 models.py || goto failed
"%PY%" -I -X utf8 bookmaker.py --%MODE% --check || goto failed
>mode.txt echo %MODE%
echo Ready. Double-click Start.cmd
pause
exit /b 0
:failed
echo Setup failed. Read the error above, check README.md and retry.
pause
exit /b 1
