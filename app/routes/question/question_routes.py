from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from app.routes.question import question_service

question_bp = Blueprint("question_bp", __name__, url_prefix="/questions")

@question_bp.route("/", methods=["POST"])
@jwt_required()
def create_question():
    data = request.get_json()
    response, code = question_service.create_question(data)
    return jsonify(response), code


@question_bp.route("/", methods=["GET"])
@jwt_required()
def get_questions():
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        question_type = request.args.get("question_type")
        search = request.args.get("search")
    except ValueError:
        return jsonify({"error": "Invalid pagination values"}), 400

    response, code = question_service.get_all_questions(
        page=page,
        page_size=page_size,
        question_type=question_type,
        search=search
    )
    return jsonify(response), code


@question_bp.route("/<question_id>", methods=["GET"])
@jwt_required()
def get_question(question_id):
    response, code = question_service.get_question_by_id(question_id)
    return jsonify(response), code
