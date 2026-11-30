from pathlib import Path
from uuid import uuid4, UUID
from functools import wraps
from hmac import compare_digest
from datetime import timedelta
import os
import json
import secrets
import warnings

from werkzeug.utils import secure_filename
from flask import (
    Flask, abort, jsonify, redirect, render_template, request,
    send_file, session, url_for
)
from PIL import Image, ImageOps, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
RESULT_DIR = DATA_DIR / "results"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULT_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".png": "PNG",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".bmp": "BMP",
    ".tif": "TIFF",
    ".tiff": "TIFF",
    ".webp": "WEBP",
}
MAX_FILE_SIZE = 25 * 1024 * 1024
MAX_PIXELS = 40_000_000

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    MAX_CONTENT_LENGTH=MAX_FILE_SIZE + 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "true").lower() == "true",
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)
Image.MAX_IMAGE_PIXELS = MAX_PIXELS
warnings.simplefilter("error", Image.DecompressionBombWarning)


def json_error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def csrf_token():
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


@app.context_processor
def inject_template_values():
    return {"csrf_token": csrf_token()}


@app.before_request
def protect_application():
    if request.endpoint in {"login", "healthz", "static"}:
        return None

    if not session.get("authenticated"):
        if request.path.startswith("/api/"):
            return json_error("Сессия завершена. Войдите в приложение заново.", 401)
        return redirect(url_for("login"))

    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        expected = session.get("csrf_token", "")
        provided = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        if not expected or not provided or not compare_digest(expected, provided):
            if request.path.startswith("/api/"):
                return json_error("Проверка безопасности не пройдена. Обновите страницу.", 403)
            abort(403)
    return None


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response


@app.get("/healthz")
def healthz():
    return jsonify({"ok": True, "service": "vascular-ai"})


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("authenticated"):
        return redirect(url_for("index"))

    configured_password = os.environ.get("APP_PASSWORD", "")
    configured_username = os.environ.get("APP_USERNAME", "team")

    if request.method == "POST":
        if not configured_password:
            return render_template(
                "login.html",
                error="На сервере не задан пароль приложения. Обратитесь к администратору.",
                setup_error=True,
            ), 503

        expected_csrf = session.get("csrf_token", "")
        provided_csrf = request.form.get("csrf_token", "")
        if not expected_csrf or not provided_csrf or not compare_digest(expected_csrf, provided_csrf):
            return render_template(
                "login.html",
                error="Страница устарела. Обновите её и попробуйте снова.",
                setup_error=False,
            ), 400

        username = request.form.get("username", "")
        password = request.form.get("password", "")
        username_ok = compare_digest(username, configured_username)
        password_ok = compare_digest(password, configured_password)

        if username_ok and password_ok:
            session.clear()
            session["authenticated"] = True
            session["csrf_token"] = secrets.token_urlsafe(32)
            session.permanent = True
            return redirect(url_for("index"))

        return render_template(
            "login.html",
            error="Неверный логин или пароль.",
            setup_error=False,
        ), 401

    csrf_token()
    return render_template("login.html", error=None, setup_error=not bool(configured_password))


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/result/<image_id>")
def result_view(image_id):
    result_path = get_image_record(image_id)
    if result_path is None:
        abort(404)

    normalized_id = str(UUID(image_id))
    metadata_path = RESULT_DIR / f"{normalized_id}.json"
    metadata = {}
    if metadata_path.is_file():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            metadata = {}

    # Fallback for files uploaded by an older version before metadata was stored.
    try:
        with Image.open(result_path) as result_image:
            fallback_width, fallback_height = result_image.size
    except OSError:
        abort(404)

    return render_template(
        "result.html",
        image_id=normalized_id,
        filename=metadata.get("filename", f"prepared_{normalized_id[:8]}.png"),
        source_format=metadata.get("source_format", "PNG"),
        size_label=metadata.get("size_label", "—"),
        width=metadata.get("width", fallback_width),
        height=metadata.get("height", fallback_height),
        preview_url=url_for("preview_image", image_id=normalized_id),
        download_url=url_for("download_image", image_id=normalized_id),
    )


@app.post("/api/upload")
def upload_image():
    uploaded = request.files.get("image")
    if uploaded is None or not uploaded.filename:
        return json_error("Выберите изображение для загрузки.")

    safe_name = secure_filename(uploaded.filename)
    if not safe_name:
        return json_error("Не удалось определить имя файла.")

    suffix = Path(safe_name).suffix.lower()
    expected_format = ALLOWED_EXTENSIONS.get(suffix)
    if expected_format is None:
        return json_error(
            "Неподдерживаемый формат. Используйте PNG, JPG, JPEG, BMP, TIFF или WEBP."
        )

    uploaded.stream.seek(0, os.SEEK_END)
    file_size = uploaded.stream.tell()
    uploaded.stream.seek(0)
    if file_size == 0:
        return json_error("Выбранный файл пуст.")
    if file_size > MAX_FILE_SIZE:
        return json_error("Файл слишком большой. Максимальный размер — 25 МБ.", 413)

    try:
        with Image.open(uploaded.stream) as check_image:
            actual_format = check_image.format
            if actual_format != expected_format:
                return json_error("Формат содержимого файла не совпадает с его расширением.")
            if getattr(check_image, "n_frames", 1) != 1:
                return json_error("Многостраничные и анимированные изображения пока не поддерживаются.")
            check_image.verify()

        uploaded.stream.seek(0)
        with Image.open(uploaded.stream) as source:
            source.load()
            image = ImageOps.exif_transpose(source)
            width, height = image.size

            if width < 1 or height < 1:
                return json_error("У изображения некорректные размеры.")
            if width * height > MAX_PIXELS:
                return json_error("Изображение слишком большое. Максимум — 40 мегапикселей.")

            # На текущем этапе сохраняется подготовленная копия.
            # Позже здесь подключается сервис сегментации.
            if image.mode == "P":
                image = image.convert("RGBA" if "transparency" in image.info else "RGB")
            elif image.mode not in ("1", "L", "LA", "RGB", "RGBA", "I;16"):
                image = image.convert("RGB")

            image_id = str(uuid4())
            result_path = RESULT_DIR / f"{image_id}.png"
            image.save(result_path, format="PNG", optimize=True)

        original_path = UPLOAD_DIR / f"{image_id}{suffix}"
        uploaded.stream.seek(0)
        with original_path.open("wb") as destination:
            while True:
                chunk = uploaded.stream.read(1024 * 1024)
                if not chunk:
                    break
                destination.write(chunk)

        if not original_path.is_file() or original_path.stat().st_size != file_size:
            result_path.unlink(missing_ok=True)
            original_path.unlink(missing_ok=True)
            return json_error("Не удалось сохранить загруженный файл на сервере.", 500)

        if not result_path.is_file() or result_path.stat().st_size == 0:
            original_path.unlink(missing_ok=True)
            result_path.unlink(missing_ok=True)
            return json_error("Не удалось подготовить изображение.", 500)

        metadata = {
            "filename": safe_name,
            "source_format": actual_format,
            "size_bytes": file_size,
            "size_label": format_bytes(file_size),
            "width": width,
            "height": height,
        }
        metadata_path = RESULT_DIR / f"{image_id}.json"
        metadata_path.write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")

        return jsonify({
            "ok": True,
            "id": image_id,
            "filename": safe_name,
            "size_bytes": file_size,
            "size_label": format_bytes(file_size),
            "width": width,
            "height": height,
            "source_format": actual_format,
            "preview_url": url_for("preview_image", image_id=image_id),
            "download_url": url_for("download_image", image_id=image_id),
            "result_url": url_for("result_view", image_id=image_id),
            "segmentation_status": "not_connected",
        })

    except (UnidentifiedImageError, OSError, SyntaxError):
        return json_error("Файл не является корректным изображением или повреждён.")
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        return json_error("Изображение превышает допустимый размер.")
    except Exception:
        app.logger.exception("Image upload failed")
        return json_error("Не удалось обработать изображение. Попробуйте другой файл.", 500)


def get_image_record(image_id):
    try:
        normalized_id = str(UUID(image_id))
    except (ValueError, TypeError, AttributeError):
        return None
    path = RESULT_DIR / f"{normalized_id}.png"
    return path if path.is_file() else None


@app.get("/api/preview/<image_id>")
def preview_image(image_id):
    path = get_image_record(image_id)
    if path is None:
        return json_error("Изображение не найдено.", 404)
    return send_file(path, mimetype="image/png", conditional=True)


@app.get("/api/download/<image_id>")
def download_image(image_id):
    path = get_image_record(image_id)
    if path is None:
        return json_error("Изображение не найдено.", 404)
    return send_file(
        path,
        mimetype="image/png",
        as_attachment=True,
        download_name=f"prepared_{image_id[:8]}.png",
    )


@app.errorhandler(413)
def file_too_large(_error):
    return json_error("Файл слишком большой. Максимальный размер — 25 МБ.", 413)


def format_bytes(size):
    if size < 1024:
        return f"{size} Б"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} КБ"
    return f"{size / (1024 * 1024):.1f} МБ"


if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    app.run(host=host, port=port, debug=False)
