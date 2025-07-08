from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.auth.decorators import roles_required
from app.routes.examination import examination_service

examination_bp = Blueprint("examination_bp", __name__, url_prefix="/examination")


@examination_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_examination():
    data = request.get_json()
    response, code = examination_service.create_examination(data)
    return jsonify(response), code


@examination_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_questions():
    page = int(request.args.get("page", 0))
    page_size = int(request.args.get("page_size", 10))
    filters = {
        "title": request.args.get("question_title")
    }

    filters = {k: v for k, v in filters.items() if v is not None}

    response, code = examination_service.get_all_examinations(page, page_size, filters)
    return jsonify(response), code
