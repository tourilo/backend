from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.auth.decorators import roles_required
from app.routes.ticket import ticket_service

ticket_bp = Blueprint("ticket", __name__, url_prefix="/api/tickets")


@ticket_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def create_ticket():
    data = request.get_json()
    user_id = get_jwt_identity()
    data["user_id"] = user_id
    response, code = ticket_service.create_ticket(data)
    return jsonify(response), code


@ticket_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_all_tickets():

    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = ticket_service.get_all_tickets(page, page_size, filters)
    return jsonify(response), code


@ticket_bp.route("/<ticket_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_ticket(ticket_id):
    response, code = ticket_service.get_ticket_by_id(ticket_id)
    return jsonify(response), code


@ticket_bp.route("/<ticket_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_ticket(ticket_id):
    data = request.get_json()
    response, code = ticket_service.update_ticket(ticket_id, data)
    return jsonify(response), code


@ticket_bp.route("/<ticket_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_ticket(ticket_id):
    response, code = ticket_service.delete_ticket(ticket_id)
    return jsonify(response), code
