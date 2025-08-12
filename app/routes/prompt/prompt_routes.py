from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.auth.decorators import roles_required
from app.routes.prompt import prompt_service

prompt_bp = Blueprint("prompt_bp", __name__, url_prefix="/prompts")


@prompt_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("manager", "admin")
def create_prompt():
    user_id = get_jwt_identity()
    data = request.get_json() or {}
    resp, code = prompt_service.create_prompt(data, user_id=user_id)
    return jsonify(resp), code


@prompt_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("manager", "admin")
def get_all_prompts():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    filters = {k: v for k, v in request.args.items() if k not in ["page", "page_size"]}
    resp, code = prompt_service.get_all_prompts(page, page_size, filters)
    return jsonify(resp), code


@prompt_bp.route("/latest", methods=["GET"])
@jwt_required()
@roles_required("manager", "admin")
def get_latest_prompt():
    resp, code = prompt_service.get_latest_prompt()
    return jsonify(resp), code


@prompt_bp.route("/<prompt_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_prompt(prompt_id):
    resp, code = prompt_service.get_prompt_by_id(prompt_id)
    return jsonify(resp), code


@prompt_bp.route("/<prompt_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_prompt(prompt_id):
    data = request.get_json() or {}
    resp, code = prompt_service.update_prompt(prompt_id, data)
    return jsonify(resp), code


@prompt_bp.route("/<prompt_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_prompt(prompt_id):
    resp, code = prompt_service.delete_prompt(prompt_id)
    return jsonify(resp), code
