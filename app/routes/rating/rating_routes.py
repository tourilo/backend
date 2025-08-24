from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.auth.decorators import roles_required
from app.routes.rating import rating_service

ratings_bp = Blueprint("ratings_bp", __name__, url_prefix="/ratings")


def _current_user_id():
    ident = get_jwt_identity()
    if isinstance(ident, dict):
        return ident.get("id") or ident.get("user_id")
    return ident


@ratings_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def upsert_rating():
    data = request.get_json() or {}
    entity_type = data.get("entity_type")
    entity_id = data.get("entity_id")
    rate = data.get("rate")

    user_id = _current_user_id()
    if not user_id:
        return jsonify({
            "error": {"en": "Unauthorized: no user_id in token", "fa": "عدم دسترسی: شناسه کاربر در توکن یافت نشد"}
        }), 401

    if not entity_type or not entity_id or rate is None:
        return jsonify({
            "error": {"en": "entity_type, entity_id and rate are required",
                      "fa": "entity_type، entity_id و rate الزامی هستند"}
        }), 400

    resp, code = rating_service.upsert_rating(user_id, entity_type, entity_id, rate)
    return jsonify(resp), code


@ratings_bp.route("/<entity_type>/<entity_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_user_and_entity_rating(entity_type, entity_id):
    user_id = _current_user_id()
    if not user_id:
        return jsonify({
            "error": {"en": "Unauthorized: no user_id in token", "fa": "عدم دسترسی: شناسه کاربر در توکن یافت نشد"}
        }), 401

    resp, code = rating_service.get_user_and_entity_rating(user_id, entity_type, entity_id)
    return jsonify(resp), code


@ratings_bp.route("/", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager", "user")
def delete_user_rating():
    data = request.get_json() or {}
    entity_type = data.get("entity_type")
    entity_id = data.get("entity_id")

    user_id = _current_user_id()
    if not user_id:
        return jsonify({
            "error": {"en": "Unauthorized: no user_id in token", "fa": "عدم دسترسی: شناسه کاربر در توکن یافت نشد"}
        }), 401

    if not entity_type or not entity_id:
        return jsonify({
            "error": {"en": "entity_type and entity_id are required",
                      "fa": "entity_type و entity_id الزامی هستند"}
        }), 400

    resp, code = rating_service.delete_user_rating(user_id, entity_type, entity_id)
    return jsonify(resp), code
