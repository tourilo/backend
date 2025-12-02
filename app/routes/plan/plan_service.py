import json
import random
import re

from dateutil.parser import isoparse
from sqlalchemy import and_

from app.extensions import db
from app.models.plan import Plan
from app.models.user import User
from app.models.user import user_favorite_plans
from app.routes.answer.answer_service import get_latest_answers_for_user
from app.routes.gpt import prompt_handling
from app.routes.prompt import prompt_service


def _validate_list_of_strings(value, field_name):
    if value is None:
        return None, None
    if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
        return {
            "error": {
                "fa": f"{field_name} باید فهرستی از رشته‌ها باشد",
                "en": f"{field_name} must be a list of strings"
            }
        }, 400
    return None, value


def _as_float(val, field_name):
    if val is None:
        return None, None
    try:
        return None, float(val)
    except (TypeError, ValueError):
        return {
            "error": {
                "fa": f"{field_name} باید عددی باشد",
                "en": f"{field_name} must be a number"
            }
        }, 400


def create_plan(data):
    try:
        required = ["title", "description", "start_date", "duration_days", "duration_nights"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        # Validate arrays
        err, required_items = _validate_list_of_strings(data.get("required_items"), "required_items")
        if err: return err
        err, facilities = _validate_list_of_strings(data.get("facilities"), "facilities")
        if err: return err

        # Validate coords
        err, latitude = _as_float(data.get("latitude"), "latitude")
        if err: return err
        err, longitude = _as_float(data.get("longitude"), "longitude")
        if err: return err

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
            difficulty_level=data.get("difficulty_level"),
            transport=data.get("transport"),
            accommodation=data.get("accommodation"),
            main_image_url=data.get("main_image_url"),
            days=data.get("days", []),
            user_id=data.get("user_id"),
            required_items=required_items,
            facilities=facilities,
            latitude=latitude,
            longitude=longitude,
            category=data.get("category"),
            suggested_price=data.get("suggested_price"),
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
        filters = filters or {}
        if filters.get("title"):
            query = query.filter(Plan.title.ilike(f"%{filters['title']}%"))
        if filters.get("origin"):
            query = query.filter(Plan.origin == filters["origin"])
        if filters.get("destination"):
            query = query.filter(Plan.destination == filters["destination"])
        if filters.get("category"):
            query = query.filter(Plan.category == filters["category"])
        if filters.get("price_from"):
            query = query.filter((Plan.suggested_price >= filters["price_from"]))
        if filters.get("price_to"):
            query = query.filter((Plan.suggested_price <= filters["price_to"]))

        pagination = query.order_by(Plan.created_at.desc()).paginate(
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
        changed = False
        for key in data.keys():
            if not hasattr(plan, key):
                continue

            val = data[key]

            if key == "title":
                if not val or not str(val).strip():
                    return {"error": {"fa": "عنوان نامعتبر است", "en": "Invalid title"}}, 400
                plan.title = str(val).strip()
                changed = True

            elif key == "start_date":
                plan.start_date = isoparse(val) if val else None
                changed = True

            elif key in ("required_items", "facilities"):
                err, lst = _validate_list_of_strings(val, key)
                if err: return err
                setattr(plan, key, lst)
                changed = True

            elif key in ("latitude", "longitude"):
                err, num = _as_float(val, key)
                if err: return err
                setattr(plan, key, num)
                changed = True

            else:
                setattr(plan, key, val)
                changed = True

        if not changed:
            return {"message": {"fa": "تغییری اعمال نشد", "en": "No changes applied"}}, 200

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


def get_user_plans(user_id, page=1, page_size=10, filters=None):
    user = User.query.get(user_id)
    if not user:
        return {"error": {"fa": "کاربر یافت نشد.", "en": "User not found."}}, 404

    try:
        filters = filters or {}

        # Base query: user's own plans
        query = Plan.query.filter(Plan.user_id == user_id)

        # Optional filters
        if filters.get("title"):
            query = query.filter(Plan.title.ilike(f"%{filters['title']}%"))
        if filters.get("origin"):
            query = query.filter(Plan.origin == filters["origin"])
        if filters.get("destination"):
            query = query.filter(Plan.destination == filters["destination"])
        if filters.get("category"):
            query = query.filter(Plan.category == filters["category"])
        if filters.get("start_date_from"):
            query = query.filter(Plan.start_date >= filters["start_date_from"])
        if filters.get("start_date_to"):
            query = query.filter(Plan.start_date <= filters["start_date_to"])
        if filters.get("price_from"):
            query = query.filter(Plan.suggested_price >= filters["price_from"])
        if filters.get("price_to"):
            query = query.filter(Plan.suggested_price <= filters["price_to"])

        # Paginate
        pagination = query.order_by(Plan.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        plans = pagination.items

        # Fetch all favorite plan_ids for this user (one query)
        fav_plan_ids = {
            pid for (pid,) in db.session.query(user_favorite_plans.c.plan_id)
            .filter(user_favorite_plans.c.user_id == user_id)
            .all()
        }

        # Serialize + mark is_liked
        content = []
        for p in plans:
            d = p.to_dict()
            d["is_liked"] = p.id in fav_plan_ids
            content.append(d)

        return {
            "content": content,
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
                "fa": "خطا در دریافت",
                "en": "Fetch failed",
                "detail": str(e)
            }
        }, 500


def get_all_plans_base_on_users(page=1, page_size=10, user_id=None, filters=None):
    try:
        query = Plan.query
        filter_clauses = []
        filters = filters or {}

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
        if filters.get("category"):
            filter_clauses.append(Plan.category == filters["category"])
        if filters.get("price_from"):
            filter_clauses.append(Plan.suggested_price >= filters["price_from"])
        if filters.get("price_to"):
            filter_clauses.append(Plan.suggested_price <= filters["price_to"])

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Plan.created_at.desc()).paginate(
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

    # Days sanity (optional)
    if p.get("days") is not None and not isinstance(p["days"], list):
        raise ValueError("days must be an array or null")

    return p


def add_suggested_price(plan_dict, model):
    # 1) ساختن پرامپت با جایگذاری Plan
    plan_json = json.dumps(plan_dict, ensure_ascii=False)
    price_prompt = f"""
تو یک دستیار قیمت‌گذاری سفر هستی. ورودی زیر یک شیء JSON از «مدل Plan» است. وظیفه تو:

1) تمام هزینه‌های سفر را بر اساس جزئیات Plan تخمین بزن و جمع کن:
   - حمل‌و‌نقل اصلی رفت‌وبرگشت بین `origin` و `destination` (هواپیما/قطار/اتوبوس/خودرو) + ترنسفرهای درون‌شهری.
   - اقامت بر اساس `duration_nights`، نوع اقامت (هتل/منزل/…)، ظرفیت موردنیاز (نفر/اتاق).
   - خوراک روزانه (صبحانه/ناهار/شام) به‌صورت متوسط.
   - فعالیت‌ها/ورودی‌ها/گردش‌ها طبق آرایه `days[].activities`.
   - راهنما/بیمه/سایر هزینه‌های متداول (اگر منطقی باشد).
   - رزرو/کارمزدها + ضریب عدم قطعیت ۱۰٪ تا ۱۵٪.
2) قیمت نهایی را «به ازای هر نفر» محاسبه کن:
   - اگر `group_size` مقدار دارد، هزینه‌های «گروهی/ثابت» را بر تعداد افراد تقسیم کن.
   - اگر `group_size` نامشخص یا null بود، مقدار 10 در نظر بگیر.
3) اگر داده‌ای در Plan نبود، با حداقل مفروضات «واقع‌بینانه و سازگار» پر کن؛ اما از داستان‌پردازی خارج از متن خودداری کن.
4) اگر `duration_days` یک روز و `duration_nights` صفر است، اقامت را صفر در نظر بگیر و فقط هزینه‌های روزانه/حمل‌ونقل/فعالیت‌ها را لحاظ کن.
5) اگر سفر «شهری/سبک» است، هزینه حمل‌ونقل درون‌شهری (تاکسی/مترو) را به‌طور متوسط لحاظ کن.
6) اگر مقصد «خارجی» برچسب دارد، هزینه‌ها را با فرض تبدیل به تومان برآورد کن (بدون فراخوانی نرخ لحظه‌ای) و نتیجه را فقط به تومان اعلام کن.
7) قیمت نهایی را به «تومان» اعلام کن و به نزدیک‌ترین ۵۰٬۰۰۰ تومان «رو به بالا» گرد کن.
8) خروجی باید «فقط یک JSON معتبر» شامل یک کلید باشد:
   {{
     "suggested_price": "<PRICE_IN_TOMAN_AS_STRING_DIGITS_ONLY>"
   }}
   - مقدار `suggested_price` باید رشته‌ای از «فقط ارقام» باشد (بدون ویرگول/فاصله/واحد/علامت).
   - مثال درست: {{"suggested_price": "2450000"}}
   - مثال نادرست: {{"suggested_price": "2,450,000 تومان"}}
9) هیچ متن اضافی، هیچ توضیح، و هیچ کلید دیگری جز `suggested_price` برنگردان.

## ورودی Plan (JSON):
{plan_json}
"""

    # 2) پرسش از مدل
    try:
        price_resp = prompt_handling.ask_gpt(prompt=price_prompt, model=model)
    except Exception as e:
        # در صورت خطا، مقداردهی پیش‌فرض یا عبور
        price_resp = {}

    # 3) استخراج امن فیلد
    sp = None
    if isinstance(price_resp, dict):
        sp = price_resp.get("suggested_price")

    # تضمین رشته و فقط ارقام
    if isinstance(sp, (int, float)):
        sp = str(int(round(sp)))
    if isinstance(sp, str):
        # حذف هر چیز غیر عددی
        digits_only = "".join(ch for ch in sp if ch.isdigit())
        sp = digits_only or None

    # اگر هنوز چیزی نداریم، یک fallback محافظه‌کارانه (مثلاً 0) بگذار
    if not sp:
        sp = "0"

    plan_dict["suggested_price"] = sp
    return plan_dict


def generate_plan(user_id):
    user = User.query.get(user_id)
    if not user:
        return {
            "error": {
                "fa": "دریافت کاربر با خطا مواجه شد.",
                "en": "Fetch user failed."
            }
        }, 500

    # 1) Fetch latest answers
    payload, code = get_latest_answers_for_user(user_id)
    if code != 200:
        return payload, code

    # 2) Extract only question_title + answer
    raw_items = []
    if isinstance(payload, dict):
        raw_items = payload.get("answers") or []
    elif isinstance(payload, list):
        raw_items = payload  # در صورتی که سرویس مستقیماً لیست برگرداند

    qa_items = []
    for a in raw_items:
        if isinstance(a, dict):
            q = (a.get("question_title") or "").strip()
            ans = (a.get("answer") or "").strip()
        else:
            q = (getattr(a, "question_title", "") or "").strip()
            ans = (getattr(a, "answer", "") or "").strip()

        if q or ans:
            qa_items.append({"question_title": q, "answer": ans})

    qa_json = json.dumps({"qa": qa_items}, ensure_ascii=False, indent=2)

    hint_obj, hint_code = prompt_service.get_latest_prompt()
    hint_text = ""
    if hint_code == 200 and isinstance(hint_obj, dict):
        hint_text = (hint_obj.get("text") or "").strip()

    user_birthday = None
    if user.birthday:
        user_birthday = user.birthday

    user_gender = None
    if user.gender:
        user_gender = user.gender

    user_first_name = None
    if user.first_name:
        user_first_name = user.first_name

    user_last_name = None
    if user.last_name:
        user_last_name = user.last_name

    # 4) Build strict prompt to force JSON Plan output (UPDATED MODEL + RULES)
    prompt = (
        "تو یک دستیار تولید برنامه سفر هستی. "
        "در زیر مجموعه‌ای از سؤال‌ها و پاسخ‌ها (JSON) را می‌بینی. "
        "فقط بر اساس این داده‌ها و نکات انتهایی، یک برنامه سفر تولید کن که دقیقاً مطابق مدل Plan باشد.\n\n"

        "## داده‌های کاربر (Q&A به صورت JSON):\n"
        f"{qa_json}\n\n"

        "## ویژگی‌های شخصی کاربر برای شخصی‌سازی:\n"
        f"- جنسیت: {user_gender if user_gender else 'نامشخص'}\n"
        f"- تاریخ تولد: {user_birthday if user_birthday else 'نامشخص'}\n"
        f"- نام: {user_first_name if user_first_name else 'نامشخص'}\n"
        f"- نام خانوادگی: {user_last_name if user_last_name else 'نامشخص'}\n\n"

        "## الزامات پاسخ (خیلی مهم):\n"
        "1) خروجی را **فقط** یک JSON معتبر برگردان، بدون هیچ متن اضافی قبل یا بعد.\n"
        "2) JSON باید **دقیقاً** با فیلدهای مدل Plan زیر هم‌خوان باشد.\n"
        "3) `start_date` باید یک رشته تاریخ معتبر به فرمت ISO-8601 با timezone باشد (مثل: 2025-09-10T09:00:00+03:30) و حتماً **حداقل ۱۵ روز بعد از تاریخ فعلی** باشد.\n"
        "4) `duration_days` و `duration_nights` باید اعداد صحیح و سازگار با برنامه باشند.\n"
        "5) اگر برخی داده‌ها در Q&A نبود، با حداقل مفروضات واقع‌بینانه و سازگار مقداردهی کن (اما از خودت داستان‌پردازی نکن).\n"
        "6) فیلد `days` باید یک آرایه از روزها باشد. هر روز حداقل شامل `day` (int)، `title` (string) و `activities` (آرایه‌ای از توضیحات کوتاه) باشد.\n"
        "7) از زبان فارسی برای توضیحات استفاده کن.\n"
        "8) اگر مقصد/مبدأ در Q&A نبود، با توجه به سرنخ‌ها و اشاره‌ها بهترین حدس کوتاه و منطقی بزن.\n"
        "9) از تکرار غیرضروری بپرهیز و برنامه‌ای منسجم و قابل‌اجرا بده.\n"
        f"10) مقدار `user_id` باید دقیقاً برابر با این مقدار باشد و هرگز تغییر نکند: \"{user_id}\".\n"
        "11) مقدار `rating` را همیشه 0 قرار بده و `rating_count` و `number_of_reviews` را در صورت عدم منبع، 0 قرار بده.\n"
        "12) مقدار `difficulty` را بر اساس ماهیت سفر حدس بزن (یکی از «خیلی آسان/آسان/متوسط/سخت»). اگر شهری و سبک است، «آسان» بده. همچنین `difficulty_level` را به‌صورت توصیفی کوتاه مقداردهی کن.\n"
        "13) اگر مقدار `group_size` مشخص نشده یا null بود، آن را 10 قرار بده.\n"
        "14) در صورت امکان، `required_items` (فهرست اقلام مورد نیاز) و `facilities` (فهرست امکانات) را به‌صورت آرایه‌ای از رشته‌های کوتاه فارسی مقداردهی کن؛ اگر نامشخص بود، null قرار بده.\n"
        "15) اگر مختصات جغرافیایی معلوم است، `latitude` و `longitude` را به‌صورت عدد اعشاری (درجه اعشاری) بده؛ در غیراینصورت null.\n"
        "16) مقدار `category` باید حتماً یکی از این موارد باشد: «ساحل»، «جنگل»، «کویر»، «شهری»، «خارجی»، «مذهبی»، «کوهستانی»، «تاریخی».\n\n"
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
        '  "days": array | null,\n'
        '  "category": string (required),\n'
        f'  "user_id": string (must always be "{user_id}"),\n'
        '  "required_items": array | null,\n'
        '  "facilities": array | null,\n'
        '  "latitude": number | null,\n'
        '  "longitude": number | null,\n'
        "}\n\n"

        "## خروجی: فقط JSON مطابق مدل Plan.\n\n"

        "## نکته/Hint (آخرین پرومپت ذخیره‌شده):\n"
        f"{hint_text}"
    )

    plan_dict = prompt_handling.ask_gpt(
        prompt=prompt,
        model=hint_obj.get("gpt_model") or "o3",
    )

    try:
        _dest_for_image = plan_dict.get("category")
        img_url = "https://media.tourilo.co/" + _dest_for_image + "_" + str(random.randint(1, 10)) + ".webp"
        plan_dict["main_image_url"] = img_url
    except Exception as e:
        plan_dict.setdefault("main_image_url", None)

    try:
        plan_dict = _normalize_plan(plan_dict, user_id)
    except Exception as e:
        return {"error": {"fa": "اعتبارسنجی برنامه ناموفق بود", "en": "Plan validation failed", "detail": str(e)}}, 400

    plan_dict = add_suggested_price(
        plan_dict=plan_dict,
        model=hint_obj.get("gpt_model") or "o3",
    )

    # ---- Persist Plan (UPDATED: new fields) ----
    try:
        lat = plan_dict.get("latitude")
        lng = plan_dict.get("longitude")
        lat = float(lat) if lat is not None else None
        lng = float(lng) if lng is not None else None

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
            days=plan_dict.get("days", []),
            user_id=plan_dict.get("user_id"),
            required_items=plan_dict.get("required_items"),
            facilities=plan_dict.get("facilities"),
            latitude=lat,
            longitude=lng,
            category=plan_dict.get("category"),
            suggested_price=plan_dict.get("suggested_price"),
        )

        db.session.add(plan)
        db.session.commit()
        return {"message": {"fa": "برنامه ایجاد شد", "en": "Plan created"}, "id": plan.id}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد با خطا", "en": "Create failed", "detail": str(e)}}, 500
