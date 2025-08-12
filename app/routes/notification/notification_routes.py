from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.auth.decorators import roles_required
from app.routes.notification import notification_service

notification_bp = Blueprint("notification", __name__, url_prefix="/notifications")


@notification_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create():
    sender_id = get_jwt_identity()
    data = request.get_json()
    data['sender_id'] = sender_id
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


@notification_bp.route("/user/get-all", methods=["GET"])
@roles_required("admin", "manager", "user")
@jwt_required()
def my_notifications():
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {k: v for k, v in request.args.items() if k not in {"page", "page_size"}}

    resp, code = notification_service.get_user_notifications(user_id=user_id, page=page, page_size=page_size,
                                                             filters=filters)
    return jsonify(resp), code


@notification_bp.route("/user/read-all", methods=["POST"])
@roles_required("admin", "manager", "user")
@jwt_required()
def mark_all_read():
    user_id = get_jwt_identity()  # from JWT auth
    resp, code = notification_service.mark_all_notifications_as_read(user_id)
    return jsonify(resp), code


@notification_bp.route("/bulk/specific-users", methods=["POST"])
@roles_required("admin", "manager")
@jwt_required()
def create_bulk_notifications_for_specific_users_route():
    user_id = get_jwt_identity()  # from JWT auth
    data = request.get_json(silent=True) or {}

    data["sender_id"] = user_id

    resp, code = notification_service.create_bulk_notifications(data)
    return jsonify(resp), code


@notification_bp.route("/bulk/all-users", methods=["POST"])
@roles_required("admin", "manager")
@jwt_required()
def create_bulk_notifications_for_all_users_route():
    user_id = get_jwt_identity()  # from JWT auth
    data = request.get_json(silent=True) or {}

    data["sender_id"] = user_id

    resp, code = notification_service.create_notification_for_all_users(data)
    return jsonify(resp), code


@notification_bp.route("/user/<notification_id>", methods=["GET"])
@roles_required("admin", "manager", "user")
@jwt_required()
def get_one_notification(notification_id):
    user_id = get_jwt_identity()  # get current authenticated user ID
    resp, code = notification_service.get_and_mark_notification_as_read(notification_id, user_id)
    return jsonify(resp), code


@notification_bp.route("/unread/count", methods=["GET"])
@roles_required("admin", "manager", "user")
@jwt_required()
def unread_notifications_count():
    user_id = get_jwt_identity()
    resp, code = notification_service.get_unread_notifications_count(user_id)
    return jsonify(resp), code
