import io
import os
import re
import uuid
from ftplib import FTP, error_perm
from datetime import datetime
from werkzeug.utils import secure_filename
import base64
from io import BytesIO
from werkzeug.datastructures import FileStorage
from app.routes.gpt import prompt_handling

# Optional: Pillow for basic media validation/dimensions (install Pillow)
try:
    from PIL import Image

    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

# -------- Config from ENV --------
FTP_HOST = os.getenv("FTP_HOST")  # e.g. "ftp.yourhost.com"
FTP_PORT = int(os.getenv("FTP_PORT", "21"))
FTP_USER = os.getenv("FTP_USER")
FTP_PASS = os.getenv("FTP_PASS")
FTP_BASE_DIR = os.getenv("FTP_BASE_DIR", "/public")  # remote dir where files are publicly served
BASE_URL = os.getenv("MEDIA_BASE_URL", "https://media.tourilo.co")  # public URL base

# Limits / validation
ALLOWED_EXT = {"jpg", "jpeg", "png", "webp", "gif"}
MAX_FILE_MB = float(os.getenv("MEDIA_MAX_MB", "12"))
MAX_FILE_BYTES = int(MAX_FILE_MB * 1024 * 1024)

# Domain enforcement for delete
DELETE_ALLOWED_DOMAIN = re.compile(
    r"^https?://(?:www\.)?media\.tourilo\.co(?::\d+)?/", re.IGNORECASE
)


class MediaError(Exception):
    def __init__(self, en, fa, status=400):
        super().__init__(en)
        self.en = en
        self.fa = fa
        self.status = status


def _connect_ftp() -> FTP:
    if not all([FTP_HOST, FTP_USER, FTP_PASS]):
        raise MediaError("FTP credentials not configured",
                         "تنظیمات FTP انجام نشده است", status=500)
    ftp = FTP()
    ftp.connect(FTP_HOST, FTP_PORT, timeout=30)
    ftp.login(FTP_USER, FTP_PASS)
    ftp.set_pasv(True)
    return ftp


def _ensure_dirs(ftp: FTP, remote_path: str):
    """
    Ensure nested directories exist on FTP. remote_path is like '/public/2025/08/18'
    """
    parts = [p for p in remote_path.split("/") if p]
    cwd_parts = []
    # Start from root
    ftp.cwd("/")
    for p in parts:
        cwd_parts.append(p)
        path_try = "/" + "/".join(cwd_parts)
        try:
            ftp.cwd(path_try)
        except error_perm:
            # Try to create then cwd
            try:
                ftp.mkd(path_try)
                ftp.cwd(path_try)
            except error_perm as e:
                raise MediaError("Cannot create remote directory",
                                 "ایجاد پوشه روی FTP ممکن نیست", status=500)


def _guess_ext(filename: str) -> str:
    name = secure_filename(filename or "")
    ext = (name.rsplit(".", 1)[-1].lower() if "." in name else "").strip()
    return ext


def _validate_file(file_storage):
    # Size check
    file_storage.stream.seek(0, io.SEEK_END)
    size = file_storage.stream.tell()
    file_storage.stream.seek(0)

    if size == 0:
        raise MediaError("Empty file", "فایل خالی است", status=400)
    if size > MAX_FILE_BYTES:
        raise MediaError(
            f"File too large (>{MAX_FILE_MB} MB)",
            f"حجم فایل بیش از {int(MAX_FILE_MB)} مگابایت است", status=413
        )

    ext = _guess_ext(file_storage.filename)
    if ext not in ALLOWED_EXT:
        raise MediaError("Unsupported file type", "نوع فایل پشتیبانی نمی‌شود", status=415)

    width = height = None
    if PIL_AVAILABLE:
        try:
            img = Image.open(file_storage.stream)
            img.verify()  # quick integrity check
            # reopen because verify() leaves file at end
            file_storage.stream.seek(0)
            img2 = Image.open(file_storage.stream)
            width, height = img2.size
            file_storage.stream.seek(0)
        except Exception:
            raise MediaError("Invalid media", "تصویر نامعتبر است", status=415)

    return ext, size, width, height


def upload_image_to_ftp(file_storage):
    """
    Uploads media, generates UUID filename, stores under /public/YYYY/MM/DD/
    Returns a JSON payload with the public URL and metadata.
    """
    ext, size, width, height = _validate_file(file_storage)

    # Path partitioning by date
    today = datetime.utcnow()
    date_rel = f"{today:%Y/%m/%d}"
    remote_dir = f"{FTP_BASE_DIR.rstrip('/')}/{date_rel}"
    _uuid = str(uuid.uuid4())
    filename = f"{_uuid}.{ext}"

    # Upload
    ftp = _connect_ftp()
    try:
        _ensure_dirs(ftp, remote_dir)
        ftp.cwd(remote_dir)

        # Make sure we are at file start
        file_storage.stream.seek(0)
        ftp.storbinary(f"STOR {filename}", file_storage.stream)

        # Optional: set permissions if hosting requires it (some FTP servers ignore SITE CHMOD)
        try:
            ftp.sendcmd(f"SITE CHMOD 644 {filename}")
        except Exception:
            pass  # ignore if not supported

    finally:
        try:
            ftp.quit()
        except Exception:
            pass

    public_url = f"{BASE_URL}/{date_rel}/{filename}"

    payload = {
        "url": public_url,
        "filename": filename,
        "relative_path": f"/{date_rel}/{filename}",
        "size_bytes": size,
        "width": width,
        "height": height,
        "mime": f"media/{'jpeg' if ext == 'jpg' else ext}",
        "message": {"en": "Uploaded", "fa": "بارگذاری شد"}
    }
    return payload


def delete_image_from_ftp(public_url: str):
    """
    Deletes media by its public URL (must belong to media.tourilo.co).
    """
    if not DELETE_ALLOWED_DOMAIN.match(public_url):
        raise MediaError("URL not allowed for deletion",
                         "حذف فقط برای دامنه media.tourilo.co مجاز است", status=400)

    # Convert URL to remote path
    # BASE_URL like 'https://media.tourilo.co'
    # We expect the remainder: '/YYYY/MM/DD/uuid.ext'
    try:
        # Strip scheme/host
        path_part = re.sub(r"^https?://[^/]+", "", public_url).split("?")[0]
        rel = path_part.lstrip("/")  # 'YYYY/MM/DD/uuid.ext'
        remote_file = f"{FTP_BASE_DIR.rstrip('/')}/{rel}"
        remote_dir = "/" + "/".join(remote_file.strip("/").split("/")[:-1])
        fname = remote_file.strip("/").split("/")[-1]
        if not fname or "." not in fname:
            raise ValueError("Bad filename")
    except Exception:
        raise MediaError("Malformed URL", "آدرس نامعتبر است", status=400)

    ftp = _connect_ftp()
    try:
        _ensure_dirs(ftp, remote_dir)  # ensures we can cwd to directory
        ftp.cwd(remote_dir)
        ftp.delete(fname)
    except error_perm as e:
        # 550 is common "not found / no permission"
        raise MediaError("File not found or cannot delete",
                         "فایل یافت نشد یا امکان حذف نیست", status=404)
    finally:
        try:
            ftp.quit()
        except Exception:
            pass


def _data_url_to_filestorage(data_url: str, filename: str = "image.png") -> FileStorage:
    """
    Convert a data:image/png;base64,... URI to a Werkzeug FileStorage
    so it works with your existing upload_image_to_ftp() pipeline.
    """
    # Example prefix: "data:image/png;base64,"
    header, b64data = data_url.split(",", 1)
    # Try to determine mimetype and extension from header
    # e.g., data:image/png;base64
    mime = "image/png"
    if header.startswith("data:") and ";base64" in header:
        mime = header[5:header.index(";base64")] or "image/png"

    # Choose extension based on mimetype
    ext = "png"
    if mime.endswith("/jpeg") or mime.endswith("/jpg"):
        ext = "jpg"
    elif mime.endswith("/webp"):
        ext = "webp"
    elif mime.endswith("/png"):
        ext = "png"

    # Ensure filename has the correct extension
    if not filename.lower().endswith(f".{ext}"):
        filename = f"{filename.rsplit('.', 1)[0]}.{ext}" if "." in filename else f"{filename}.{ext}"

    raw = base64.b64decode(b64data)
    bio = BytesIO(raw)
    bio.seek(0)

    # Build a FileStorage object (Werkzeug)
    fs = FileStorage(stream=bio, filename=filename, content_type=mime)
    return fs


def generate_and_upload_destination_images(destination: str, size: str = "1024x1024",
                                           style: str = "cinematic, high detail, travel poster, vibrant colors"):
    """
    1) Generate a single image with OpenAI
    2) Upload it to FTP
    3) Return a dict with only 'main_url'
    """
    # Generate ONE base64 data URL
    bundle = prompt_handling.generate_destination_images(destination, n=1, size=size, style=style)
    data_url = bundle["main"]

    # Create a friendly filename hint; actual final name is set by your FTP uploader
    hint_name = f"{destination.lower().replace(',', '').replace(' ', '_')}_main.png"
    fs = _data_url_to_filestorage(data_url, filename=hint_name)

    # Upload and get public URL
    payload = upload_image_to_ftp(fs)

    # Clean up stream
    try:
        fs.stream.close()
    except Exception:
        pass

    return {
        "main_url": payload["url"]
    }
