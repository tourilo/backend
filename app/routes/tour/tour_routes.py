from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.auth.decorators import roles_required
from app.routes.tour import tour_service

tour_bp = Blueprint("tour_bp", __name__, url_prefix="/tours")


@tour_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_tour():
    data = request.get_json()
    response, code = tour_service.create_tour(data)
    return jsonify(response), code


@tour_bp.route("/with-likes", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_all_tours_with_likes():
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = tour_service.get_all_tours_base_on_users(page, page_size, user_id, filters)
    return jsonify(response), code

@tour_bp.route("/admin-panel", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_all_tours_for_admin_panel():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = tour_service.get_all_tours_for_update(page, page_size, filters)
    return jsonify(response), code


@tour_bp.route("/", methods=["GET"])
def get_all_tours():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = tour_service.get_all_tours_for_all(page, page_size, filters)
    return jsonify(response), code


@tour_bp.route("/<tour_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_tour(tour_id):
    response, code = tour_service.get_tour_by_id(tour_id)
    return jsonify(response), code


@tour_bp.route("/<tour_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_tour(tour_id):
    data = request.get_json()
    response, code = tour_service.update_tour(tour_id, data)
    return jsonify(response), code


@tour_bp.route("/<tour_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_tour(tour_id):
    response, code = tour_service.delete_tour(tour_id)
    return jsonify(response), code
