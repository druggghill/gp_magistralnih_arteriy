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
    echo Docker is not running. Start Docker Desktop first.
    pause
    exit /b 1
)

echo Before continuing, verify:
echo 1. DOMAIN in .env is a real public domain pointing to this server.
echo 2. TCP ports 80 and 443 are allowed through Windows Firewall and router.
echo 3. SESSION_COOKIE_SECURE=true in .env.
echo 4. APP_PASSWORD and SECRET_KEY are strong unique values.
echo.
choice /M "Start HTTPS deployment now"
if errorlevel 2 exit /b 0

docker compose --profile https up --build -d
if errorlevel 1 (
    echo HTTPS startup failed. Check Docker logs and Caddy configuration.
    pause
    exit /b 1
)

echo.
echo HTTPS deployment started. Open https://DOMAIN-FROM-ENV
echo Check logs with windows\logs.bat or docker compose logs -f caddy
pause
