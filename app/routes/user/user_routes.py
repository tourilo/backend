from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt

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
    new_access_token = create_access_token(identity=user_id)
    return jsonify(access_token=new_access_token)


@user_bp.route("/me", methods=["GET"])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    return jsonify({"id": user.id, "username": user.username})


@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):
    return jwt_payload['jti'] in jwt_blacklist


@user_bp.route("/logout", methods=["POST"])
@jwt_required(refresh=True)
def logout():
    jti = get_jwt()["jti"]
    jwt_blacklist.add(jti)
    return {"msg": "Successfully logged out"}, 200


@user_bp.route("/update", methods=["PUT"])
@jwt_required()
def update_user():
    data = request.get_json()
    user_id = get_jwt_identity()

    response, code = user_service.update(user_id, data)

    return jsonify(response), code