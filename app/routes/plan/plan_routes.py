from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import celery
from app.auth.decorators import roles_required
from app.routes.plan import plan_service
from app.tasks import gpt_task

plan_bp = Blueprint("plan_bp", __name__, url_prefix="/plans")


@plan_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager")
def create_plan():
    data = request.get_json()
    response, code = plan_service.create_plan(data)
    return jsonify(response), code


@plan_bp.route("/with-likes", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_all_plans_with_likes():
    user_id = get_jwt_identity()
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = plan_service.get_all_plans_base_on_users(page, page_size, user_id, filters)
    return jsonify(response), code


@plan_bp.route("/", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_all_plans():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = plan_service.get_all_plans(page, page_size, filters)
    return jsonify(response), code


@plan_bp.route("/<plan_id>", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_plan(plan_id):
    response, code = plan_service.get_plan_by_id(plan_id)
    return jsonify(response), code


@plan_bp.route("/<plan_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "manager")
def update_plan(plan_id):
    data = request.get_json()
    response, code = plan_service.update_plan(plan_id, data)
    return jsonify(response), code


@plan_bp.route("/<plan_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "manager")
def delete_plan(plan_id):
    response, code = plan_service.delete_plan(plan_id)
    return jsonify(response), code


@plan_bp.route("/my-plans", methods=["GET"])
@jwt_required()
@roles_required("admin", "manager", "user")
def get_user_plans():
    user_id = get_jwt_identity()

    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))

    filters = {
        key: value
        for key, value in request.args.items()
        if key not in ["page", "page_size"]
    }

    response, code = plan_service.get_user_plans(user_id, page, page_size, filters)
    return jsonify(response), code


@plan_bp.route("/generate-plan", methods=["POST"])
@jwt_required()
@roles_required("admin", "manager", "user")
def generate_plans():
    user_id = get_jwt_identity()
    task = gpt_task.generate_plan_task.delay(user_id)
    return jsonify({"task_id": task.id, "status": "queued"}), 202


@plan_bp.route("/tasks/<task_id>", methods=["GET"])
@jwt_required()
def task_status(task_id):
    res = celery.AsyncResult(task_id)
    if res.state == "PENDING":
        return jsonify({"status": "pending"}), 200
    if res.state == "STARTED":
        return jsonify({"status": "running"}), 200
    if res.state == "SUCCESS":
        payload = res.get()
        return jsonify({"status": "done", **payload}), 200
    # FAILURE/REVOKED
    return jsonify({"status": "failed", "error": str(res.info)}), 500

