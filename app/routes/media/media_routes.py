from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.auth.decorators import roles_required
from app.routes.media import media_service

media_bp = Blueprint("media_bp", __name__, url_prefix="/media")


@media_bp.route("/ftp/upload", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def upload_to_ftp():
    if "file" not in request.files:
        return jsonify({"error": {"en": "No file part", "fa": "فایلی ارسال نشده است"}}), 400

    file = request.files["file"]
    if not file or file.filename == "":
        return jsonify({"error": {"en": "Empty filename", "fa": "نام فایل خالی است"}}), 400

    try:
        payload = media_service.upload_image_to_ftp(file)
        return jsonify(payload), 201
    except media_service.MediaError as e:
        return jsonify({"error": {"en": e.en, "fa": e.fa}}), e.status
    except Exception as e:
        return jsonify({"error": {"en": "Upload failed", "fa": "بارگذاری ناموفق بود"}}), 500


@media_bp.route("/ftp/remove", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager", "user")
def remove_from_ftp():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": {"en": "url is required", "fa": "آدرس فایل الزامی است"}}), 400

    try:
        media_service.delete_image_from_ftp(url)
        return jsonify({"message": {"en": "Deleted", "fa": "حذف شد"}}), 200
    except media_service.MediaError as e:
        return jsonify({"error": {"en": e.en, "fa": e.fa}}), e.status
    except Exception as e:
        return jsonify({"error": {"en": "Delete failed", "fa": "حذف ناموفق بود"}}), 500
