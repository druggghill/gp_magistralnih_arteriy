@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo   ГП магистральных артерий - сборка Windows-приложения
echo ==========================================

if not exist ".venv\Scripts\python.exe" (
    py -m venv .venv
    if errorlevel 1 goto error
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto error

python -m pip install --upgrade pip
if errorlevel 1 goto error

python -m pip install -r requirements-desktop.txt
if errorlevel 1 goto error

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name GP_Magistralnyh_Arteriy ^
  --collect-all webview ^
  --hidden-import=webview.platforms.edgechromium ^
  --hidden-import=webview.platforms.winforms ^
  desktop_app.py

if errorlevel 1 goto error

echo.
echo ==========================================
echo Build completed:
echo %CD%\dist\GP_Magistralnyh_Arteriy.exe
echo ==========================================
pause
exit /b 0

:error
echo.
echo Build failed. Check the error messages above.
pause
exit /b 1
