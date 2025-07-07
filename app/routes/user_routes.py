from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models.user import User
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from app.redis_conf import redis_config
import random
from kavenegar import *

user_bp = Blueprint('user_bp', __name__, url_prefix="/users")


# @user_bp.route("/register", methods=["POST"])
# def register():
#     data = request.get_json()
#     if User.query.filter_by(username=data['username']).first():
#         return jsonify({"msg": "Username already exists"}), 400
#     user = User(username=data['username'])
#     user.set_password(data['password'])
#     db.session.add(user)
#     db.session.commit()
#     return jsonify({"msg": "User registered"}), 201


@user_bp.route("/send-otp", methods=["POST"])
def send_otp():
    data = request.get_json()
    if not User.query.filter_by(username=data['username']).first():
        user = User(username=data['username'])
        db.session.add(user)
        db.session.commit()
    redis_client = redis_config.initialize()

    otp = f"{random.randint(10000, 99999)}"
    redis_key = f"otp:{data['username']}"

    # api = KavenegarAPI()
    # params = {'sender': '2000660110', 'receptor': '09924664362', 'message': '.وب سرویس پیام کوتاه کاوه نگار'}
    # response = api.sms_send(params)
    # try:
    #     api = KavenegarAPI('325034594862546B63765035356678446243733846456431384E564550583975314E697866667A664B746F3D',
    #                        timeout=20)
    #     params = {
    #         'receptor': data['username'],
    #         'template': 'tourilo-otp',
    #         'token': otp,
    #         'type': 'sms',  # sms vs call
    #     }
    #     response = api.verify_lookup(params)
    #     print(response)
    #
    # except APIException as e:
    #     print(e)
    # except HTTPException as e:
    #     print(e)
    print("SENT")

    redis_client.setex(redis_key, 120, otp)

    print(f"OTP for {data['username']}: {otp}")

    return jsonify({"message": "OTP sent successfully."}), 200


@user_bp.route("/login", methods=["POST"])
def verify_otp():
    data = request.get_json()
    username = data.get('username')
    entered_otp = data.get('otp')

    if not username or not entered_otp:
        return jsonify({"error": "Username and OTP are required"}), 400

    redis_client = redis_config.initialize()

    redis_key = f"otp:{username}"
    stored_otp = redis_client.get(redis_key)

    if stored_otp is None:
        return jsonify({"error": "OTP expired or not found"}), 400
    stored_otp = stored_otp.decode("utf-8")
    if stored_otp == entered_otp:
        redis_client.delete(redis_key)
        user = User.query.filter_by(username=data['username']).first()
        if user:
            access_token = create_access_token(identity=user.id)
            refresh_token = create_refresh_token(identity=user.id)

            return jsonify({
                "access_token": access_token,
                "refresh_token": refresh_token
            })
    else:
        return jsonify({"error": "Invalid OTP"}), 400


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
