# Windows helper scripts

Запускайте эти `.bat` файлы двойным щелчком из папки `windows`.

- `prepare-config.bat` — создаёт `.env` из шаблона и открывает его в Блокноте.
- `start-lan.bat` — запускает сервер для закрытой локальной сети и открывает его на этом компьютере.
- `stop-lan.bat` — останавливает LAN-конфигурацию.
- `logs.bat` — показывает последние логи сервера.
- `start-https.bat` — запускает конфигурацию с Caddy/HTTPS. Использовать только после настройки домена, DNS, firewall и портов 80/443.

Docker Desktop должен быть запущен до `start-lan.bat` и `start-https.bat`.
