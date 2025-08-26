from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.auth.decorators import roles_required
from app.routes.comment import comment_service

comment_bp = Blueprint("comment_bp", __name__, url_prefix="/comment")


@comment_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def create_comment():
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    response, code = comment_service.create_comment(data, user_id)
    return jsonify(response), code


@comment_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_comments():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = comment_service.get_all_comments(page, page_size, filters)
    return jsonify(response), code


@comment_bp.route("/<comment_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_comment(comment_id):
    response, code = comment_service.get_comment_by_id(comment_id)
    return jsonify(response), code


@comment_bp.route("/<comment_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_comment(comment_id):
    data = request.get_json() or {}
    response, code = comment_service.update_comment(comment_id, data)
    return jsonify(response), code


@comment_bp.route("/<comment_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_comment(comment_id):
    response, code = comment_service.delete_comment(comment_id)
    if code == 204:
        return "", 204
    return jsonify(response), code


@comment_bp.route("/<comment_id>/verify", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def verify_comment(comment_id):
    data = request.get_json()
    response, code = comment_service.verify_comment(comment_id, data)
    return jsonify(response), code


@comment_bp.route("/valid", methods=["GET"])
def get_valid_comments():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = comment_service.get_all_valid_comments(page, page_size, filters)
    return jsonify(response), code

