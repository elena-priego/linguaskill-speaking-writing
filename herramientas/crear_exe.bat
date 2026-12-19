@echo off
chcp 65001 >nul
cd /d "%~dp0\.."
if not exist .venv\Scripts\python.exe (echo Primero ejecuta instalar.bat & pause & exit /b 1)
.venv\Scripts\python.exe -m pip install pyinstaller || exit /b 1
.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name LinguaskillSimulador --collect-all faster_whisper --collect-all ctranslate2 --collect-all edge_tts --hidden-import pyttsx3.drivers --hidden-import pyttsx3.drivers.sapi5 main.py || exit /b 1
rem los datos y carpetas de trabajo van junto al .exe (editables y portables)
xcopy /e /i /y datos dist\LinguaskillSimulador\datos >nul
if exist modelos xcopy /e /i /y modelos dist\LinguaskillSimulador\modelos >nul
echo.
echo Listo: dist\LinguaskillSimulador\LinguaskillSimulador.exe
pause
