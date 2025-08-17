from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.auth.decorators import roles_required
from app.routes.page import page_service

home_page_bp = Blueprint("page", __name__, url_prefix="/page-section")


@home_page_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_section():
    data = request.get_json()
    response, code = page_service.create_page_section(data)
    return jsonify(response), code


@home_page_bp.route("/", methods=["GET"])
def get_sections():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }


    response, code = page_service.get_all_sections(page, page_size, filters)
    return jsonify(response), code


@home_page_bp.route("/<page_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_section(page_id):
    data = request.get_json()
    response, code = page_service.update_page_section(page_id, data)
    return jsonify(response), code
