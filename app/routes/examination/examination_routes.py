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
def get_examinations():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = examination_service.get_all_examinations(page, page_size, filters)
    return jsonify(response), code


@examination_bp.route("/<exam_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager")
def get_exam(exam_id):
    response, code = examination_service.get_examination_by_id(exam_id)
    return jsonify(response), code


@examination_bp.route("/<exam_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_exam(exam_id):
    response, code = examination_service.delete_examination(exam_id)
    return jsonify(response), code


@examination_bp.route("/<exam_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_exam(exam_id):
    data = request.get_json()
    response, code = examination_service.update_examination(exam_id, data)
    return jsonify(response), code


@examination_bp.route("/default-examination/<exam_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_default_exam(exam_id):
    response, code = examination_service.update_default_exam(exam_id)
    return jsonify(response), code


@examination_bp.route("/get-default-examination", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_default_exam():
    response, code = examination_service.get_default_exam()
    return jsonify(response), code
