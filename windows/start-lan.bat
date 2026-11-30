@echo off
setlocal
cd /d "%~dp0.."

if not exist ".env" (
    echo .env not found. Run windows\prepare-config.bat first.
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo Docker is not running. Start Docker Desktop and wait for Engine running.
    pause
    exit /b 1
)

docker compose -f docker-compose.yml -f docker-compose.lan.yml up --build -d
if errorlevel 1 (
    echo Server startup failed. Check the messages above.
    pause
    exit /b 1
)

echo.
echo ГП магистральных артерий запущено.
echo Local address: http://localhost:8001
echo Find this computer's LAN IPv4 address with ipconfig.
echo Other team members use: http://SERVER-LAN-IP:8001
start "" "http://localhost:8001"
pause
