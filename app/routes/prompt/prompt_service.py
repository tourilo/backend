from app.extensions import db
from app.models.prompt import Prompt


def create_prompt(data, user_id=None):
    try:
        text = (data.get("text") or "").strip()
        if not text:
            return {"error": {"fa": "متن اجباری است", "en": "text is required"}}, 400

        gpt_model = (data.get("gpt_model") or "o3").strip()

        prompt = Prompt(text=text, user_id=user_id or data.get("user_id"), gpt_model=gpt_model)
        db.session.add(prompt)
        db.session.commit()
        return {"message": {"fa": "پرومپت ایجاد شد", "en": "Prompt created"}, "id": prompt.id}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد با خطا", "en": "Create failed", "detail": str(e)}}, 500


def get_all_prompts(page=1, page_size=10, filters=None):
    try:
        query = Prompt.query
        if filters:
            if filters.get("text"):
                query = query.filter(Prompt.text.ilike(f"%{filters['text']}%"))
            if filters.get("gpt_model"):
                query = query.filter(Prompt.gpt_model == filters["gpt_model"])
            if filters.get("created_from"):
                query = query.filter(Prompt.created_at >= filters["created_from"])
            if filters.get("created_to"):
                query = query.filter(Prompt.created_at <= filters["created_to"])

        pagination = query.order_by(Prompt.created_at.desc()).paginate(
            page=page, per_page=page_size, error_out=False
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


def get_prompt_by_id(prompt_id):
    prompt = Prompt.query.get(prompt_id)
    if not prompt:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404
    return prompt.to_dict(), 200


def update_prompt(prompt_id, data):
    prompt = Prompt.query.get(prompt_id)
    if not prompt:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404
    try:
        if "text" in data:
            text = (data.get("text") or "").strip()
            if not text:
                return {"error": {"fa": "متن اجباری است", "en": "text is required"}}, 400
            prompt.text = text
        if "gpt_model" in data:
            gpt_model = (data.get("gpt_model") or "o3").strip()
            prompt.gpt_model = gpt_model
        db.session.commit()
        return {"message": {"fa": "به‌روزرسانی شد", "en": "Updated"}}, 202
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا", "en": "Update failed", "detail": str(e)}}, 500


def delete_prompt(prompt_id):
    prompt = Prompt.query.get(prompt_id)
    if not prompt:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404
    try:
        db.session.delete(prompt)
        db.session.commit()
        return {"message": {"fa": "حذف شد", "en": "Deleted"}}, 204
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا", "en": "Delete failed", "detail": str(e)}}, 500


def get_latest_prompt():
    p = Prompt.query.order_by(Prompt.created_at.desc()).first()

    if not p:
        return {"error": {"fa": "پرومپتی یافت نشد", "en": "No prompt found"}}, 404
    return p.to_dict(), 200
