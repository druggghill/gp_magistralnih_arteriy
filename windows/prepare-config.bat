@echo off
setlocal
cd /d "%~dp0.."

if not exist ".env" (
    copy ".env.example" ".env" >nul
    if errorlevel 1 (
        echo Could not create .env from .env.example
        pause
        exit /b 1
    )
    echo Created .env
) else (
    echo .env already exists. It will not be overwritten.
)

notepad ".env"
echo.
echo Save .env after editing. Do not share it or commit it to Git.
pause
