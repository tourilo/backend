from dateutil.parser import isoparse
from sqlalchemy import and_

from app.extensions import db
from app.models.plan import Plan
from app.models.user import User
from app.models.user import user_favorite_plans
from app.routes.answer.answer_service import get_latest_answers_for_user


def create_plan(data):
    try:
        required = ["title", "description", "start_date", "duration_days", "duration_nights"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        plan = Plan(
            title=data["title"],
            description=data["description"],
            start_date=isoparse(data["start_date"]),
            duration_days=data["duration_days"],
            duration_nights=data["duration_nights"],
            group_size=data.get("group_size"),
            difficulty=data.get("difficulty"),
            transportation=data.get("transportation"),
            settlement=data.get("settlement"),
            origin=data.get("origin"),
            destination=data.get("destination"),
            rating=data.get("rating"),
            rating_count=data.get("rating_count"),
            number_of_reviews=data.get("number_of_reviews", 0),
            difficulty_level=data["difficulty_level"],
            transport=data["transport"],
            accommodation=data["accommodation"],
            main_image_url=data.get("main_image_url"),
            gallery_images=data.get("gallery_images", []),
            days=data.get("days", []),
            user_id=data.get("user_id"),
        )

        db.session.add(plan)
        db.session.commit()

        return {"message": {"fa": "برنامه ایجاد شد", "en": "Plan created"}, "id": plan.id}, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد با خطا", "en": "Create failed", "detail": str(e)}}, 500


def get_all_plans(page=1, page_size=10, filters=None):
    try:
        query = Plan.query
        if filters:
            if filters.get("title"):
                query = query.filter(Plan.title.ilike(f"%{filters['title']}%"))
            if filters.get("origin"):
                query = query.filter(Plan.origin == filters["origin"])
            if filters.get("destination"):
                query = query.filter(Plan.destination == filters["destination"])

        pagination = query.order_by(Plan.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )
        return {
            "content": [p.to_dict() for p in pagination.items],
            "pageable": {
                "page": pagination.page,
                "page_size": pagination.per_page,
                "total_items": pagination.total,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev
            }
        }, 200
    except Exception as e:
        return {"error": {"fa": "خطا در دریافت", "en": "Fetch failed", "detail": str(e)}}, 500


def get_plan_by_id(plan_id):
    plan = Plan.query.get(plan_id)
    if not plan:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404
    return plan.to_dict(), 200


def update_plan(plan_id, data):
    plan = Plan.query.get(plan_id)
    if not plan:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404

    try:
        for key, val in data.items():
            if hasattr(plan, key):
                if key == "start_date":
                    val = isoparse(val)
                setattr(plan, key, val)
        db.session.commit()
        return {"message": {"fa": "به‌روزرسانی شد", "en": "Updated"}}, 202
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا", "en": "Update failed", "detail": str(e)}}, 500


def delete_plan(plan_id):
    plan = Plan.query.get(plan_id)
    if not plan:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404
    try:
        db.session.delete(plan)
        db.session.commit()
        return {"message": {"fa": "حذف شد", "en": "Deleted"}}, 204
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا", "en": "Delete failed", "detail": str(e)}}, 500


def get_user_plans(user_id):
    user = User.query.get(user_id)
    if not user:
        return {
            "error": {
                "fa": "کاربر یافت نشد.",
                "en": "User not found."
            }
        }, 404

    plans = Plan.query.filter_by(user_id=user_id).all()
    return {
        "plans": [plan.to_dict() for plan in plans]
    }, 200


def get_all_plans_base_on_users(page=1, page_size=10, user_id=None, filters=None):
    try:
        query = Plan.query
        filter_clauses = []

        if filters:
            if filters.get("title"):
                filter_clauses.append(Plan.title.ilike(f"%{filters['title']}%"))
            if filters.get("origin"):
                filter_clauses.append(Plan.origin == filters["origin"])
            if filters.get("destination"):
                filter_clauses.append(Plan.destination == filters["destination"])
            if filters.get("start_date_from"):
                filter_clauses.append(Plan.start_date >= filters["start_date_from"])
            if filters.get("start_date_to"):
                filter_clauses.append(Plan.start_date <= filters["start_date_to"])

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Plan.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [p.to_dict() for p in pagination.items]

        if user_id:
            liked_ids = {
                row[0] for row in
                db.session.query(user_favorite_plans.c.plan_id)
                .filter(user_favorite_plans.c.user_id == user_id)
                .all()
            }
            for item in result:
                item["is_liked"] = item["id"] in liked_ids

        return {
            "content": result,
            "pageable": {
                "page": pagination.page,
                "page_size": pagination.per_page,
                "total_items": pagination.total,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev
            }
        }, 200

    except Exception as e:
        return {
            "error": {
                "fa": "دریافت برنامه‌ها با خطا مواجه شد.",
                "en": "Fetch plans failed.",
                "detail": str(e)
            }
        }, 500


import json

def generate_plan(user_id):
    answers, code = get_latest_answers_for_user(user_id)
    if code != 200:
        return answers, code

    # Keep only question_title + answer as objects
    qa_items = []
    for a in answers or []:
        q = (a.get("question_title") or "").strip()
        ans = (a.get("answer") or "").strip()
        if q or ans:
            qa_items.append({"question_title": q, "answer": ans})

    qa_json = json.dumps({"qa": qa_items}, ensure_ascii=False, indent=2)

    prompt = (
        "در زیر مجموعه‌ای از سؤال‌ها و پاسخ‌ها را به‌صورت JSON دریافت می‌کنی. "
        "این اطلاعات را نگه‌دار و فقط بر اساس آن‌ها خروجی بده.\n\n"
        f"{qa_json}\n\n"
        "نکات:\n"
        "1) از خودت چیزی اضافه نکن.\n"
        "2) اگر داده‌ای ناقص بود، از همان استفاده کن.\n"
        "3) خروجی را خلاصه، دقیق و ساخت‌یافته ارائه بده."
    )

    return {"prompt": prompt}, 200
