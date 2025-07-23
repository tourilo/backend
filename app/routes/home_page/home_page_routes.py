from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.auth.decorators import roles_required
from app.routes.home_page import home_page_service

home_page_bp = Blueprint("home_page", __name__, url_prefix="/api/home-section")


@home_page_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_section():
    data = request.get_json()
    response, code = home_page_service.create_home_section(data)
    return jsonify(response), code


@home_page_bp.route("/", methods=["GET"])
def get_sections():
    response, code = home_page_service.get_all_sections()
    return jsonify(response), code


@home_page_bp.route("/<section_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_section(section_id):
    data = request.get_json()
    response, code = home_page_service.update_home_section(section_id, data)
    return jsonify(response), code
