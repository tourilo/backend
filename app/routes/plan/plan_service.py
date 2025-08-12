import json

from dateutil.parser import isoparse
from sqlalchemy import and_
from app.routes.prompt import prompt_service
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
import re
import requests
from dateutil.parser import isoparse

from app.extensions import db
from app.models.plan import Plan
from app.routes.prompt import prompt_service

CDN_BASE = "https://cdn.yourapp.com"

def _slugify(text: str) -> str:
    text = (text or "").strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text or "destination"

def _normalize_plan(p: dict, user_id: str) -> dict:
    # Enforce user_id
    p["user_id"] = user_id

    # Required defaults
    p["rating"] = 0
    p["rating_count"] = p.get("rating_count") or 0
    p["number_of_reviews"] = p.get("number_of_reviews") or 0

    # Group size default
    if not p.get("group_size"):
        p["group_size"] = 10

    # Difficulty defaults
    if not p.get("difficulty"):
        p["difficulty"] = "آسان"
    if not p.get("difficulty_level"):
        p["difficulty_level"] = "Urban Easy (شهری/سبک)"

    # Ensure start_date is valid ISO
    if not p.get("start_date"):
        raise ValueError("start_date is required")
    try:
        # will raise if invalid
        _ = isoparse(p["start_date"])
    except Exception:
        raise ValueError("start_date must be ISO-8601 with timezone")

    # Images: ensure exactly 4 gallery images; set main_image if missing
    dest_slug = _slugify(p.get("destination") or "")
    gallery = p.get("gallery_images") or []

    # pad placeholders to 4
    while len(gallery) < 4:
        gallery.append(f"{CDN_BASE}/trips/{dest_slug}/placeholder-{len(gallery)+1}.jpg")
    p["gallery_images"] = gallery[:4]

    if not p.get("main_image_url"):
        p["main_image_url"] = p["gallery_images"][0]

    # Days sanity (optional)
    if p.get("days") is not None and not isinstance(p["days"], list):
        raise ValueError("days must be an array or null")

    return p

def generate_plan(user_id):
    # 1) Fetch latest answers
    answers, code = get_latest_answers_for_user(user_id)
    if code != 200:
        return answers, code

    # 2) Extract only question_title + answer
    qa_items = []
    for a in answers or []:
        q = (a.get("question_title") or "").strip()
        ans = (a.get("answer") or "").strip()
        if q or ans:
            qa_items.append({"question_title": q, "answer": ans})

    qa_json = json.dumps({"qa": qa_items}, ensure_ascii=False, indent=2)

    # 3) Fetch latest prompt hint for this user (FIX: pass user_id)
    hint_obj, hint_code = prompt_service.get_latest_prompt(user_id)
    hint_text = ""
    if hint_code == 200 and isinstance(hint_obj, dict):
        hint_text = (hint_obj.get("text") or "").strip()

    # 4) Build strict prompt to force JSON Plan output
    prompt = (
        "تو یک دستیار تولید برنامه سفر هستی. "
        "در زیر مجموعه‌ای از سؤال‌ها و پاسخ‌ها (JSON) را می‌بینی. "
        "فقط بر اساس این داده‌ها و نکات انتهایی، یک برنامه سفر تولید کن که دقیقاً مطابق مدل Plan باشد.\n\n"

        "## داده‌های کاربر (Q&A به صورت JSON):\n"
        f"{qa_json}\n\n"

        "## الزامات پاسخ (خیلی مهم):\n"
        "1) خروجی را **فقط** یک JSON معتبر برگردان، بدون هیچ متن اضافی قبل یا بعد.\n"
        "2) JSON باید **دقیقاً** با فیلدهای مدل Plan زیر هم‌خوان باشد.\n"
        "3) `start_date` را به فرمت ISO-8601 با timezone (مثل: 2025-09-10T09:00:00+03:30) بده.\n"
        "4) `duration_days` و `duration_nights` باید اعداد صحیح و سازگار با برنامه باشند.\n"
        "5) اگر برخی داده‌ها در Q&A نبود، با حداقل مفروضات واقع‌بینانه و سازگار مقداردهی کن (اما از خودت داستان‌پردازی نکن).\n"
        "6) فیلد `days` باید یک آرایه از روزها باشد. هر روز حداقل شامل `day` (int)، `title` (string) و `activities` (آرایه‌ای از توضیحات کوتاه) باشد.\n"
        "7) از زبان فارسی برای توضیحات استفاده کن.\n"
        "8) اگر مقصد/مبدأ در Q&A نبود، با توجه به سرنخ‌ها و اشاره‌ها بهترین حدس کوتاه و منطقی بزن.\n"
        "9) از تکرار غیرضروری بپرهیز و برنامه‌ای منسجم و قابل‌اجرا بده.\n"
        f"10) مقدار `user_id` باید دقیقاً برابر با این مقدار باشد و هرگز تغییر نکند: \"{user_id}\".\n"
        "11) مقدار `rating` را همیشه 0 قرار بده و `rating_count` و `number_of_reviews` را در صورت عدم منبع، 0 قرار بده.\n"
        "12) مقدار `difficulty` را بر اساس ماهیت سفر حدس بزن (یکی از «خیلی آسان/آسان/متوسط/سخت»). اگر شهری و سبک است، «آسان» بده. همچنین `difficulty_level` را به‌صورت توصیفی کوتاه مقداردهی کن.\n"
        "13) `main_image_url` را یک URL واحد و `gallery_images` را دقیقا ۴ URL مرتبط با مقصد قرار بده.\n"
        "14) اگر مقدار `group_size` مشخص نشده یا null بود، آن را 10 قرار بده.\n"
        "اگر مطمئن نیستی، از الگوی مسیر CDN داخلی استفاده کن مثل "
        "\"https://cdn.yourapp.com/trips/{destination-slug}/...\" و برای نام فایل‌ها از جاذبه‌های شاخص استفاده کن.\n\n"

        "## مدل Plan (فیلدها و نوع داده):\n"
        "{\n"
        '  "title": string (required),\n'
        '  "description": string (required),\n'
        '  "start_date": string (ISO 8601 with timezone, required),\n'
        '  "duration_days": integer (required),\n'
        '  "duration_nights": integer (required),\n'
        '  "group_size": integer | null,\n'
        '  "difficulty": string | null,\n'
        '  "transportation": string | null,\n'
        '  "settlement": string | null,\n'
        '  "origin": string | null,\n'
        '  "destination": string | null,\n'
        '  "rating": number | null,\n'
        '  "rating_count": integer | null,\n'
        '  "number_of_reviews": integer | null,\n'
        '  "difficulty_level": string | null,\n'
        '  "transport": string | null,\n'
        '  "accommodation": string | null,\n'
        '  "main_image_url": string | null,\n'
        '  "gallery_images": array | null,\n'
        '  "days": array | null,\n'
        f'  "user_id": string (must always be "{user_id}")\n'
        "}\n\n"

        "## خروجی: فقط JSON مطابق مدل Plan.\n\n"

        "## نکته/Hint (آخرین پرومپت ذخیره‌شده):\n"
        f"{hint_text}"
    )

    # ---- Call your local GPT API ----
    try:
        gpt_resp = requests.post(
            "http://localhost:8000/gpt-request",
            json={"prompt": prompt},
            timeout=60
        )
        if gpt_resp.status_code != 200:
            return {"error": {"fa": "خطا در GPT", "en": "GPT error", "detail": gpt_resp.text}}, 502
    except Exception as e:
        return {"error": {"fa": "اتصال به GPT ناموفق بود", "en": "GPT connection failed", "detail": str(e)}}, 502

    # Expect the body to be a JSON string shaped like Plan
    try:
        plan_dict = gpt_resp.json()
        if isinstance(plan_dict, dict) and "prompt" in plan_dict and "choices" in plan_dict:
            # If your proxy returns OpenAI-style envelope, extract content accordingly (adjust if needed)
            plan_dict = plan_dict["choices"][0]["message"]["content"]
            plan_dict = json.loads(plan_dict)
        elif isinstance(plan_dict, str):
            plan_dict = json.loads(plan_dict)
    except Exception as e:
        return {"error": {"fa": "پاسخ GPT JSON معتبر نبود", "en": "Invalid GPT JSON", "detail": str(e)}}, 500

    # ---- Normalize & enforce rules ----
    try:
        plan_dict = _normalize_plan(plan_dict, user_id)
    except Exception as e:
        return {"error": {"fa": "اعتبارسنجی برنامه ناموفق بود", "en": "Plan validation failed", "detail": str(e)}}, 400

    # ---- Persist Plan ----
    try:
        plan = Plan(
            title=plan_dict["title"],
            description=plan_dict["description"],
            start_date=isoparse(plan_dict["start_date"]),
            duration_days=plan_dict["duration_days"],
            duration_nights=plan_dict["duration_nights"],
            group_size=plan_dict.get("group_size"),
            difficulty=plan_dict.get("difficulty"),
            transportation=plan_dict.get("transportation"),
            settlement=plan_dict.get("settlement"),
            origin=plan_dict.get("origin"),
            destination=plan_dict.get("destination"),
            rating=plan_dict.get("rating"),
            rating_count=plan_dict.get("rating_count"),
            number_of_reviews=plan_dict.get("number_of_reviews", 0),
            difficulty_level=plan_dict.get("difficulty_level"),
            transport=plan_dict.get("transport"),
            accommodation=plan_dict.get("accommodation"),
            main_image_url=plan_dict.get("main_image_url"),
            gallery_images=plan_dict.get("gallery_images", []),
            days=plan_dict.get("days", []),
            user_id=plan_dict.get("user_id"),
        )
        db.session.add(plan)
        db.session.commit()
        return {"message": {"fa": "برنامه ایجاد شد", "en": "Plan created"}, "id": plan.id}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد با خطا", "en": "Create failed", "detail": str(e)}}, 500
