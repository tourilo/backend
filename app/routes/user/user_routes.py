from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt

from app.auth.decorators import roles_required
from app.extensions import jwt, jwt_blacklist
from app.models.user import User
from app.routes.user import user_service

user_bp = Blueprint('user_bp', __name__, url_prefix="/users")


@user_bp.route("/verify-user", methods=["POST"])
def verify_user():
    data = request.get_json()
    return jsonify(user_service.verify_user(data['username'])), 200


@user_bp.route("/send-otp", methods=["POST"])
def send_otp():
    data = request.get_json()
    username = data['username']
    response, code = user_service.send_otp(username)
    return jsonify(response), code


@user_bp.route("/otp-login", methods=["POST"])
def verify_otp():
    data = request.get_json()
    username = data.get('username')
    entered_otp = data.get('otp')
    response, code = user_service.login_with_otp(username, entered_otp)
    return jsonify(response), code


@user_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    response, code = user_service.login_with_password(username, password)
    return jsonify(response), code


@user_bp.route("/register", methods=["POST"])
@jwt_required()
@roles_required("user")
def register():
    data = request.get_json()
    password = data.get('password')
    user_id = get_jwt_identity()
    response, code = user_service.register(user_id, password)
    return jsonify(response), code


@user_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    user_id = get_jwt_identity()
    response, code = user_service.refresh(user_id)
    return jsonify(access_token=response), code


@user_bp.route("/profile", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({
            "error": {
                "en": "User not found",
                "fa": "کاربر یافت نشد"
            }
        }), 404
    return jsonify(user.to_dict()), 200


@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    return jwt_payload['jti'] in jwt_blacklist


@user_bp.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():
    jti = get_jwt()["jti"]
    jwt_blacklist.add(jti)
    return {
        "message": {
            "en": "Successfully logged out",
            "fa": "خروج با موفقیت انجام شد"
        }
    }, 200


@user_bp.route("/update", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager", "user")
def update_user():
    data = request.get_json()
    user_id = get_jwt_identity()
    response, code = user_service.update(user_id, data)
    return jsonify(response), code


@user_bp.route("/create-admin", methods=["POST"])
@jwt_required()
@roles_required("manager")
def create_admin():
    data = request.get_json()
    response, code = user_service.create_admin(data)
    return jsonify(response), code


@user_bp.route("/update-admin", methods=["PUT"])
@jwt_required()
@roles_required("manager")
def update_admin():
    data = request.get_json()
    response, code = user_service.update_admin(data)
    return jsonify(response), code


@user_bp.route("/delete-admin/<admin_id>", methods=["DELETE"])
@jwt_required()
@roles_required("manager")
def delete_admin(admin_id):
    response, code = user_service.delete_admin(admin_id)
    return jsonify(response), code


@user_bp.route("/admins", methods=["GET"])
@jwt_required()
@roles_required("manager")
def get_admins():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = user_service.get_all_admins(page, page_size, filters)
    return jsonify(response), code


@user_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("manager", "admin")
def get_users():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = user_service.get_all_users(page, page_size, filters)
    return jsonify(response), code


@user_bp.route("/favorites", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager", "user")
def update_favorites():
    data = request.get_json()
    user_id = get_jwt_identity()
    response, code = user_service.update_favorites(user_id, data)
    return jsonify(response), code


@user_bp.route("/favorites/plans", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_favorite_plans():
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }
    response, code = user_service.get_favorite_plans(user_id, page, page_size, filters)
    return jsonify(response), code


@user_bp.route("/favorites/tours", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_favorite_tours():
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = user_service.get_favorite_tours(user_id, page, page_size, filters)
    return jsonify(response), code


@user_bp.route("/change-password/send-otp", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def change_password_send_otp():
    user_id = get_jwt_identity()
    username = User.query.get(user_id).username
    response, code = user_service.send_otp(username)
    return jsonify(response), code


@user_bp.route("/change-password/new-password", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def change_password():
    user_id = get_jwt_identity()
    data = request.get_json()
    response, code = user_service.update_password(user_id, data)
    return jsonify(response), code
