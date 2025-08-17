from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.auth.decorators import roles_required
from app.routes.answer import answer_service

answers_bp = Blueprint("answers_bp", __name__, url_prefix="/answers")


@answers_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def save_user_answer():
    data = request.get_json(silent=True) or {}
    user_id = get_jwt_identity()

    resp, code = answer_service.save_answer(user_id, data)
    return jsonify(resp), code


@answers_bp.route("/latest", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_my_latest_answers():
    user_id = get_jwt_identity()
    resp, code = answer_service.get_latest_answers_for_user(user_id)
    return jsonify(resp), code


@answers_bp.route("/latest/<user_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_latest_answers_for_user(user_id):
    resp, code = answer_service.get_latest_answers_for_user(user_id)
    return jsonify(resp), code


@answers_bp.route("/latest/question/<question_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_latest_answer_for_question(question_id):
    user_id = get_jwt_identity()
    resp, code = answer_service.get_latest_answer_for_question(user_id, question_id)
    return jsonify(resp), code


@answers_bp.route("/finish-exam/<exam_id>", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_latest_answer_for_question(exam_id):
    user_id = get_jwt_identity()
    resp, code = answer_service.finish_exam(exam_id, user_id)
    return jsonify(resp), code


