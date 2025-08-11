from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.auth.decorators import roles_required
from app.routes.notification import notification_service

notification_bp = Blueprint("notification", __name__, url_prefix="/notifications")


@notification_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create():
    user_id = get_jwt_identity()
    data = request.get_json()
    data['user_id'] = user_id
    response, code = notification_service.create_notification(data)
    return jsonify(response), code


@notification_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_all():
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    filters["user_id"] = user_id

    response, code = notification_service.get_all_notifications(page=page, page_size=page_size, filters=filters)
    return jsonify(response), code


@notification_bp.route("/<notification_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_one(notification_id):
    response, code = notification_service.get_notification_by_id(notification_id)
    return jsonify(response), code


@notification_bp.route("/<notification_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update(notification_id):
    data = request.get_json()
    response, code = notification_service.update_notification(notification_id, data)
    return jsonify(response), code


@notification_bp.route("/<notification_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager", "user")
def delete(notification_id):
    response, code = notification_service.delete_notification(notification_id)
    return jsonify(response), code
