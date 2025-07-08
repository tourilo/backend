from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.auth.decorators import roles_required
from app.routes.question import question_service

question_bp = Blueprint("question_bp", __name__, url_prefix="/questions")


@question_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_question():
    data = request.get_json()
    response, code = question_service.create_question(data)
    return jsonify(response), code


@question_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_questions():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    filters = {
        "question_title": request.args.get("question_title"),
        "question_type": request.args.get("question_type"),
        "date_from": request.args.get("date_from"),
        "date_to": request.args.get("date_to")
    }

    filters = {k: v for k, v in filters.items() if v is not None}

    response, code = question_service.get_all_questions(page, page_size, filters)
    return jsonify(response), code


@question_bp.route("/<question_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_question(question_id):
    response, code = question_service.get_question_by_id(question_id)
    return jsonify(response), code


@question_bp.route("/<question_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_question(question_id):
    data = request.get_json()
    response, code = question_service.update_question(question_id, data)
    return jsonify(response), code


@question_bp.route("/<question_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_question(question_id):
    response, code = question_service.delete_question(question_id)
    return jsonify(response), code


@question_bp.route("/question-types", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def question_types():
    response, code = question_service.get_question_types()
    return jsonify(response), code