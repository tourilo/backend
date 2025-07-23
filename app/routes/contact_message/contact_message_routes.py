from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.auth.decorators import roles_required
from app.routes.contact_message import contact_message_service

contact_bp = Blueprint("contact_bp", __name__, url_prefix="/contact-messages")


@contact_bp.route("/", methods=["POST"])
def create_message():
    data = request.get_json()
    response, code = contact_message_service.create_contact_message(data)
    return jsonify(response), code


@contact_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_messages():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = contact_message_service.get_all_contact_messages(page, page_size, filters)
    return jsonify(response), code


@contact_bp.route("/<message_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_message(message_id):
    response, code = contact_message_service.delete_contact_message(message_id)
    return jsonify(response), code


@contact_bp.route("/<message_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_message(message_id):
    response, code = contact_message_service.get_message_by_id(message_id)
    return jsonify(response), code
