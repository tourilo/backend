from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.auth.decorators import roles_required
from app.routes.destination import destination_service

destination_bp = Blueprint("destination_bp", __name__, url_prefix="/destination")


@destination_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_destination():
    data = request.get_json() or {}
    response, code = destination_service.create_destination(data)
    return jsonify(response), code


@destination_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_all_destinations():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }
    response, code = destination_service.get_all_destinations(page, page_size, filters)
    return jsonify(response), code


@destination_bp.route("/<dest_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_destination(dest_id):
    response, code = destination_service.get_destination_by_id(dest_id)
    return jsonify(response), code


@destination_bp.route("/<dest_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_destination(dest_id):
    data = request.get_json() or {}
    response, code = destination_service.update_destination(dest_id, data)
    return jsonify(response), code


@destination_bp.route("/<dest_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_destination(dest_id):
    response, code = destination_service.delete_destination(dest_id)
    return jsonify(response), code


@destination_bp.route("/best-destination", methods=["GET"])
def get_best_destination():
    response, code = destination_service.get_best_destination(0, 8)
    return jsonify(response), code

