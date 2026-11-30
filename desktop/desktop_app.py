from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
import json
import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog

import webview

APP_TITLE = "ГП магистральных артерий"
CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "VascularAI"
CONFIG_PATH = CONFIG_DIR / "config.json"


def load_server_url():
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return str(data.get("server_url", "")).strip()
    except (OSError, ValueError, TypeError):
        return ""


def save_server_url(server_url):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps({"server_url": server_url}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def valid_server_url(value):
    parsed = urlsplit(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc) and not parsed.username


def ask_server_url(initial=""):
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    while True:
        value = simpledialog.askstring(
            APP_TITLE,
            "Введите адрес сервера «ГП магистральных артерий»:\n\n"
            "Например: https://vascular.example.org\n"
            "Или адрес в локальной сети: http://192.168.1.10:8000",
            initialvalue=initial,
            parent=root,
        )
        if value is None:
            root.destroy()
            return None

        value = value.strip().rstrip("/")
        if valid_server_url(value):
            root.destroy()
            return value

        messagebox.showerror(
            APP_TITLE,
            "Адрес должен начинаться с http:// или https:// и содержать имя сервера или IP.",
            parent=root,
        )


def server_is_available(server_url):
    with urlopen(server_url + "/healthz", timeout=6) as response:
        return response.status == 200


def resolve_server_url():
    current = load_server_url()
    while True:
        if not current:
            current = ask_server_url()
            if current is None:
                return None

        try:
            if server_is_available(current):
                save_server_url(current)
                return current
            raise RuntimeError("Сервер вернул неожиданный ответ.")
        except Exception:
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            retry = messagebox.askyesno(
                APP_TITLE,
                "Не удалось подключиться к серверу:\n"
                f"{current}\n\n"
                "Проверьте подключение и адрес сервера.\n"
                "Хотите изменить адрес сервера?",
                parent=root,
            )
            root.destroy()
            if not retry:
                return None
            current = ask_server_url(current)
            if current is None:
                return None


def main():
    if "--configure" in sys.argv:
        CONFIG_PATH.unlink(missing_ok=True)

    server_url = resolve_server_url()
    if not server_url:
        return

    webview.create_window(
        APP_TITLE,
        server_url,
        width=1440,
        height=940,
        min_size=(1000, 700),
        background_color="#f5f8fd",
        text_select=True,
    )
    webview.start(debug=False)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            APP_TITLE,
            "Не удалось запустить приложение «ГП магистральных артерий».\n\n"
            f"{exc}\n\n"
            "Проверьте, установлен ли Microsoft Edge WebView2 Runtime.",
            parent=root,
        )
        root.destroy()
