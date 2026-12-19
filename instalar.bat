@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ============================================================
echo  Instalacion - Linguaskill Speaking (todo queda en esta carpeta)
echo ============================================================
rem Busca Python 3.11+ (probando el lanzador py y luego python)
set "PY="
for %%V in (3.13 3.12 3.11 3.14) do (
  if not defined PY (
    py -%%V -c "import sys" >nul 2>&1 && set "PY=py -%%V"
  )
)
if not defined PY (
  python -c "import sys;sys.exit(0 if sys.version_info>=(3,11) else 1)" >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo ERROR: no se encuentra Python 3.11 o superior. Instalalo desde https://www.python.org/downloads/
  echo        y marca "Add python.exe to PATH". Despues vuelve a ejecutar este archivo.
  pause & exit /b 1
)
echo Usando: %PY%
if exist .venv rmdir /s /q .venv
%PY% -m venv .venv || (echo ERROR creando el entorno virtual & pause & exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || (echo ERROR instalando dependencias. Se necesita internet. & pause & exit /b 1)
echo.
set /p DESC="Descargar ahora el modelo de transcripcion 'small' (~500 MB, solo una vez)? [S/n]: "
if /i not "%DESC%"=="n" python herramientas\descargar_modelo.py small
echo.
echo Listo. Para arrancar el programa haz doble clic en ejecutar.bat
pause
