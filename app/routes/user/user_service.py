import os
import random
from datetime import date

from flask_jwt_extended import create_access_token, create_refresh_token
from kavenegar import *
from sqlalchemy import and_

from app.extensions import db
from app.models.plan import Plan
from app.models.tour import Tour
from app.models.user import User, user_favorite_plans, user_favorite_tours
from app.redis_conf import redis_config
from app.routes.notification import notification_service


def _parse_iso_date(value):
    if not value:
        return None
    try:
        # accepts "YYYY-MM-DD"
        return date.fromisoformat(value)
    except Exception:
        return None


def verify_user(username):
    if not User.query.filter_by(username=username).first():
        redis_client = redis_config.initialize()

        otp = f"{random.randint(10000, 99999)}"
        redis_key = f"otp:{username}"

        send_otp_by_sms_provider(username, otp)
        redis_client.setex(redis_key, 120, otp)

        return {"system_user": False}

    return {"system_user": True}


def send_otp_by_sms_provider(username, otp):
    try:
        api_key = os.getenv("KAVEHNEGAR_API_KEY")
        api = KavenegarAPI(api_key)
        params = {
            'receptor': username,
            'template': 'tourilo-otp',
            'token': otp,
            'type': 'sms',  # sms vs call
        }
        api.verify_lookup(params)

    except APIException as e:
        print(e)
    except HTTPException as e:
        print(e)


def login_with_otp(username, entered_otp):
    if not username or not entered_otp:
        return {
            "error": {
                "en": "Username and OTP are required",
                "fa": "نام کاربری و کد یک‌بارمصرف الزامی است"
            }
        }, 400

    redis_client = redis_config.initialize()

    redis_key = f"otp:{username}"
    stored_otp = redis_client.get(redis_key)

    if stored_otp is None:
        return {
            "error": {
                "en": "OTP expired or not found",
                "fa": "کد یک‌بارمصرف منقضی شده یا یافت نشد"
            }
        }, 400

    stored_otp = stored_otp.decode("utf-8")

    if stored_otp == entered_otp:
        redis_client.delete(redis_key)
        user = User.query.filter_by(username=username).first()
        if user:
            access_token = create_access_token(identity=user.id, additional_claims={"role": user.role})
            refresh_token = create_refresh_token(identity=user.id)
        else:
            user = User(username=username, role="user")
            db.session.add(user)
            db.session.commit()

            user = User.query.filter_by(username=username).first()
            if user:
                access_token = create_access_token(identity=user.id, additional_claims={"role": user.role})
                refresh_token = create_refresh_token(identity=user.id)
        if access_token and refresh_token:
            return {
                "access_token": access_token,
                "refresh_token": refresh_token
            }, 200
        else:
            return {
                "error": {
                    "en": "Something went wrong!",
                    "fa": "مشکلی پیش آمده است!"
                }
            }, 500
    else:
        return {
            "error": {
                "en": "Invalid OTP",
                "fa": "کد یک‌بارمصرف نامعتبر است"
            }
        }, 400


def login_with_password(username, password):
    user = User.query.filter_by(username=username).first()
    if not user or not password or not user.check_password(password):
        return {
            "error": {
                "en": "Invalid credentials",
                "fa": "اطلاعات ورود نامعتبر است"
            }
        }, 400

    access_token = create_access_token(identity=user.id, additional_claims={"role": user.role})
    refresh_token = create_refresh_token(identity=user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token
    }, 200


def send_otp(username):
    if User.query.filter_by(username=username).first():
        redis_client = redis_config.initialize()

        otp = f"{random.randint(10000, 99999)}"
        redis_key = f"otp:{username}"

        send_otp_by_sms_provider(username, otp)

        redis_client.setex(redis_key, 120, otp)

        return {
            "message": {
                "en": "OTP sent successfully.",
                "fa": "کد یک‌بارمصرف با موفقیت ارسال شد."
            }
        }, 200

    return {
        "error": {
            "en": "User does not exist",
            "fa": "کاربر وجود ندارد"
        }
    }, 400


def register(user_id, password):
    user = User.query.get(user_id)
    if not user:
        return {
            "error": {
                "en": "User does not exist",
                "fa": "کاربر وجود ندارد"
            }
        }, 400

    user.set_password(password)
    db.session.commit()

    notification_service.create_notification({
        "title": "خوش آمدید به توریلو",
        "message": "به توریلو خوش آمدید! خوشحالیم که به جمع ما پیوستید. لطفاً برای شروع، اطلاعات کاربری خود را تکمیل نمایید.",
        "sender_id": 1,
        "receiver_id": user.id,
        "priority": "normal",
        "type": "general",
        "link": f"https://tourilo.co/dashboard/{user.role}/profile"
    })
    return {
        "message": {
            "en": "User registered",
            "fa": "کاربر ثبت‌نام شد"
        }
    }, 201


def update(user_id, data):
    user = User.query.get(user_id)
    if not user:
        return {"error": {"en": "User not found", "fa": "کاربر یافت نشد"}}, 404

    updatable_fields = ['first_name', 'last_name', 'email', 'gender', 'birthday', 'profile_image']  # <- updated

    updated = False
    for field in updatable_fields:
        if field in data:
            if field == "birthday":
                bday = _parse_iso_date(data["birthday"])
                if data["birthday"] and not bday:
                    return {"error": {"en": "Invalid birthday format. Use YYYY-MM-DD",
                                      "fa": "فرمت تاریخ تولد نامعتبر است (YYYY-MM-DD)"}}, 400
                setattr(user, "birthday", bday)
            else:
                setattr(user, field, data[field])
            updated = True

    if not updated and not data.get('password'):
        return {"error": {"en": "No valid fields provided to update",
                          "fa": "فیلدهای معتبری برای به‌روزرسانی ارائه نشده است"}}, 400

    if data.get('password'):
        user.set_password(data['password'])

    try:
        db.session.commit()
        return {"message": {"en": "User updated successfully", "fa": "کاربر با موفقیت به‌روزرسانی شد"}}, 202
    except Exception:
        db.session.rollback()
        return {"error": {"en": "Update failed", "fa": "به‌روزرسانی انجام نشد"}}, 500


def refresh(user_id):
    user = User.query.get(user_id)
    if user:
        new_access_token = create_access_token(identity=user_id, additional_claims={"role": user.role})
        return new_access_token, 200
    return {
        "error": {
            "en": "User not found",
            "fa": "کاربر یافت نشد"
        }
    }, 404


def create_admin(data):
    username = data.get("username")
    if not username:
        return {
            "error": {
                "en": "Username is required",
                "fa": "نام کاربری الزامی است"
            }
        }, 400

    existing = User.query.filter_by(username=username).first()
    if existing:
        return {
            "error": {
                "en": "Username already exists",
                "fa": "نام کاربری قبلاً ثبت شده است"
            }
        }, 409

    user = User(
        username=username,
        role="admin"
    )
    user.set_password(data.get("password"))
    db.session.add(user)

    try:
        db.session.commit()
        return {
            "message": {
                "en": "Admin user created",
                "fa": "کاربر مدیر ایجاد شد"
            },
            "id": user.id
        }, 201
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Create admin failed",
                "fa": "ایجاد مدیر ناموفق بود"
            }
        }, 500


def get_all_admins(page=1, page_size=10, filters=None):
    try:
        query = User.query
        filters = filters or {}
        filter_clauses = []

        filter_clauses.append(User.role == "admin")

        # removed 'age', added 'gender', 'birthday'
        allowed_fields = {"username", "first_name", "last_name", "email", "gender", "birthday"}

        for key, value in filters.items():
            if key in allowed_fields:
                column_attr = getattr(User, key)
                if key == "birthday":
                    bday = _parse_iso_date(value)
                    if bday:
                        filter_clauses.append(column_attr == bday)
                    else:
                        # ignore invalid date filter
                        pass
                elif hasattr(column_attr.type, "python_type") and column_attr.type.python_type is str:
                    filter_clauses.append(column_attr.ilike(f"%{value}%"))
                else:
                    filter_clauses.append(column_attr == value)

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(User.username.asc()).paginate(page=page, per_page=page_size, error_out=False)
        result = [user.to_dict() for user in pagination.items]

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
    except Exception:
        return {"error": {"en": "Fetch admins failed", "fa": "دریافت مدیران ناموفق بود"}}, 500


def get_all_users(page=1, page_size=10, filters=None):
    try:
        query = User.query
        filters = filters or {}
        filter_clauses = []

        filter_clauses.append(User.role == "user")

        # removed 'age', added 'gender', 'birthday'
        allowed_fields = {"username", "first_name", "last_name", "email", "gender", "birthday"}

        for key, value in filters.items():
            if key in allowed_fields:
                column_attr = getattr(User, key)
                if key == "birthday":
                    bday = _parse_iso_date(value)
                    if bday:
                        filter_clauses.append(column_attr == bday)
                elif hasattr(column_attr.type, "python_type") and column_attr.type.python_type is str:
                    filter_clauses.append(column_attr.ilike(f"%{value}%"))
                else:
                    filter_clauses.append(column_attr == value)

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(User.username.asc()).paginate(page=page, per_page=page_size, error_out=False)
        result = [user.to_dict() for user in pagination.items]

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
    except Exception:
        return {"error": {"en": "Fetch users failed", "fa": "دریافت کاربران ناموفق بود"}}, 500


def update_favorites(user_id, data):
    content_id = data.get("id")
    like = data.get("like")

    if content_id is None or like is None:
        return {
            "error": {
                "fa": "شناسه و وضعیت علاقه‌مندی الزامی است.",
                "en": "Content ID and like status are required."
            }
        }, 400

    user = User.query.get(user_id)
    if not user:
        return {
            "error": {
                "fa": "کاربر یافت نشد.",
                "en": "User not found."
            }
        }, 404

    plan = Plan.query.get(content_id)
    tour = Tour.query.get(content_id)

    if not plan and not tour:
        return {
            "error": {
                "fa": "برنامه یا تور مورد نظر یافت نشد.",
                "en": "No plan or tour found with the given ID."
            }
        }, 404

    target_list = user.favorite_plans if plan else user.favorite_tours
    item = plan if plan else tour

    if like:
        if item not in target_list:
            target_list.append(item)
            db.session.commit()
        return {
            "message": {
                "fa": "به علاقه‌مندی‌ها اضافه شد.",
                "en": "Added to favorites."
            }
        }, 200
    else:
        if item in target_list:
            target_list.remove(item)
            db.session.commit()
        return {
            "message": {
                "fa": "از علاقه‌مندی‌ها حذف شد.",
                "en": "Removed from favorites."
            }
        }, 200


def get_favorite_plans(user_id, page=1, page_size=10, filters=None):
    try:
        user = User.query.get(user_id)
        if not user:
            return {
                "error": {
                    "fa": "کاربر یافت نشد.",
                    "en": "User not found."
                }
            }, 404

        filters = filters or {}

        # Convert relationship to queryable object
        query = (
            Plan.query
            .join(user_favorite_plans, user_favorite_plans.c.plan_id == Plan.id)
            .filter(user_favorite_plans.c.user_id == user_id)
        )

        filter_clauses = []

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

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        # Apply pagination
        pagination = query.order_by(Plan.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [p.to_dict() for p in pagination.items]

        # Mark all as liked (since they are favorite_plans)
        for item in result:
            item["is_liked"] = True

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
                "fa": "دریافت برنامه‌های مورد علاقه با خطا مواجه شد.",
                "en": "Fetch favorite plans failed.",
                "detail": str(e)
            }
        }, 500


def get_favorite_tours(user_id, page=1, page_size=10, filters=None):
    try:
        user = User.query.get(user_id)
        if not user:
            return {
                "error": {
                    "fa": "کاربر یافت نشد.",
                    "en": "User not found."
                }
            }, 404

        filters = filters or {}

        # Only the tours favorited by this user
        query = (
            Tour.query
            .join(user_favorite_tours, user_favorite_tours.c.tour_id == Tour.id)
            .filter(user_favorite_tours.c.user_id == user_id)
        )

        filter_clauses = []

        if filters.get("title"):
            filter_clauses.append(Tour.title.ilike(f"%{filters['title']}%"))
        if filters.get("origin"):
            filter_clauses.append(Tour.origin == filters["origin"])
        if filters.get("destination"):
            filter_clauses.append(Tour.destination == filters["destination"])
        if filters.get("start_date_from"):
            filter_clauses.append(Tour.start_date >= filters["start_date_from"])
        if filters.get("start_date_to"):
            filter_clauses.append(Tour.start_date <= filters["start_date_to"])
        if filters.get("destination_id"):
            filter_clauses.append(Tour.destination_id == filters["destination_id"])
        if filters.get("category"):
            filter_clauses.append(Tour.category == filters["category"])
        if filters.get("tour_category"):
            filter_clauses.append(Tour.tour_category == filters["tour_category"])
        if filters.get("price_from") is not None:
            filter_clauses.append(Tour.price >= filters["price_from"])
        if filters.get("price_to") is not None:
            filter_clauses.append(Tour.price <= filters["price_to"])

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Tour.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [t.to_dict() for t in pagination.items]
        for item in result:
            item["is_liked"] = True  # all are favorites by construction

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
                "fa": "دریافت تورهای مورد علاقه با خطا مواجه شد.",
                "en": "Fetch favorite tours failed.",
                "detail": str(e)
            }
        }, 500


def update_password(user_id, data):
    user = User.query.get(user_id)
    username = user.username
    entered_otp = data.get('otp')
    redis_client = redis_config.initialize()

    redis_key = f"otp:{username}"
    stored_otp = redis_client.get(redis_key)

    if stored_otp is None:
        return {
            "error": {
                "en": "OTP expired or not found",
                "fa": "کد یک‌بارمصرف منقضی شده یا یافت نشد"
            }
        }, 400

    stored_otp = stored_otp.decode("utf-8")

    if stored_otp == entered_otp:
        redis_client.delete(redis_key)
        new_password = data.get('new_password')
        if new_password:
            user.set_password(data['new_password'])
        try:
            db.session.commit()
            return {
                "message": {
                    "en": "User updated successfully",
                    "fa": "کاربر با موفقیت به‌روزرسانی شد"
                }
            }, 202
        except Exception as e:
            db.session.rollback()
            return {
                "error": {
                    "en": "Update failed",
                    "fa": "به‌روزرسانی انجام نشد"
                }
            }, 500


def update_admin(data):
    admin_id = data['admin_id']
    admin = User.query.get(admin_id)
    if not admin or admin.role != "admin":
        return {"error": {"en": "Admin not found", "fa": "مدیر یافت نشد"}}, 404

    if "role" in data and data.get("role") != "admin":
        return {"error": {"en": "Changing role is not allowed for this endpoint",
                          "fa": "تغییر نقش در این عملیات مجاز نیست"}}, 400

    if "username" in data:
        new_username = (data.get("username") or "").strip()
        if not new_username:
            return {"error": {"en": "Username cannot be empty", "fa": "نام کاربری نمی‌تواند خالی باشد"}}, 400
        existing = User.query.filter(User.username == new_username, User.id != admin.id).first()
        if existing:
            return {"error": {"en": "Username already exists", "fa": "نام کاربری قبلاً ثبت شده است"}}, 409
        admin.username = new_username

    # updatable fields (removed age, added gender, birthday)
    for f in ["first_name", "last_name", "email", "gender", "birthday"]:
        if f in data:
            if f == "birthday":
                bday = _parse_iso_date(data["birthday"])
                if data["birthday"] and not bday:
                    return {"error": {"en": "Invalid birthday format. Use YYYY-MM-DD",
                                      "fa": "فرمت تاریخ تولد نامعتبر است (YYYY-MM-DD)"}}, 400
                setattr(admin, "birthday", bday)
            else:
                setattr(admin, f, data.get(f))

    if data.get("password"):
        admin.set_password(data["password"])

    try:
        db.session.commit()
        return {"message": {"en": "Admin updated successfully", "fa": "مدیر با موفقیت به‌روزرسانی شد"}}, 202
    except Exception as e:
        db.session.rollback()
        return {"error": {"en": "Update admin failed", "fa": "به‌روزرسانی مدیر ناموفق بود", "detail": str(e)}}, 500


def delete_admin(admin_id):
    admin = User.query.get(admin_id)
    if not admin or admin.role != "admin":
        return {
            "error": {
                "en": "Admin not found",
                "fa": "مدیر یافت نشد"
            }
        }, 404

    try:
        db.session.delete(admin)
        db.session.commit()
        return {
            "message": {
                "en": "Admin deleted successfully",
                "fa": "مدیر با موفقیت حذف شد"
            }
        }, 204
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Delete admin failed",
                "fa": "حذف مدیر ناموفق بود",
                "detail": str(e)
            }
        }, 500
