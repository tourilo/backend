from dateutil.parser import isoparse
from sqlalchemy import and_

from app.extensions import db
from app.models.tour import Tour
from app.models.destination import Destination
from app.models.user import user_favorite_tours


# ---------- helpers ----------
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


def _validate_gallery(value):
    if value is None:
        return None, None
    if not isinstance(value, list):
        return {
            "error": {
                "fa": "gallery_images باید فهرست باشد",
                "en": "gallery_images must be a list"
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


# ---------- CRUD ----------
def create_tour(data):
    try:
        required_fields = ["title", "description", "start_date", "duration_days", "duration_nights"]
        for field in required_fields:
            if not data.get(field):
                return {
                    "error": {"fa": f"{field} الزامی است.", "en": f"{field} is required."}
                }, 400

        # validate arrays
        err, required_items = _validate_list_of_strings(data.get("required_items"), "required_items")
        if err: return err
        err, facilities = _validate_list_of_strings(data.get("facilities"), "facilities")
        if err: return err
        err, gallery_images = _validate_gallery(data.get("gallery_images"))
        if err: return err

        # validate coords
        err, latitude = _as_float(data.get("latitude"), "latitude")
        if err: return err
        err, longitude = _as_float(data.get("longitude"), "longitude")
        if err: return err

        # validate destination FK if provided
        destination_id = data.get("destination_id")
        if destination_id:
            if not Destination.query.get(destination_id):
                return {"error": {"fa": "مقصد یافت نشد", "en": "Destination not found"}}, 400

        tour = Tour(
            title=data["title"],
            description=data["description"],
            start_date=isoparse(data["start_date"]),
            duration_days=data.get("duration_days", 0),
            duration_nights=data.get("duration_nights", 0),
            group_size=data.get("group_size"),
            difficulty=data.get("difficulty"),
            difficulty_description=data.get("difficulty_description"),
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
            gallery_images=gallery_images if gallery_images is not None else data.get("gallery_images", []),
            enabled=data.get("enabled", True),
            required_items=required_items,
            facilities=facilities,
            latitude=latitude,
            longitude=longitude,
            destination_id=destination_id,
            category=data["category"],
            price=data["price"],
            tour_category=data["tour_category"],
            button_name=data["button_name"],
            button_link=data["button_link"]
        )
        db.session.add(tour)
        db.session.commit()

        return {"message": {"fa": "تور با موفقیت ایجاد شد.", "en": "Tour created successfully."}, "id": tour.id}, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد تور با خطا مواجه شد.", "en": "Create tour failed.", "detail": str(e)}}, 500


def get_all_tours(page=1, page_size=10, filters=None):
    try:
        query = Tour.query
        filter_clauses = []

        if filters:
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
            if filters.get("price_from"):
                filter_clauses.append(Tour.price >= filters["price_from"])
            if filters.get("price_to"):
                filter_clauses.append(Tour.price <= filters["price_to"])

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Tour.created_at.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        result = [t.to_dict() for t in pagination.items]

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
        return {"error": {"fa": "دریافت تورها با خطا مواجه شد.", "en": "Fetch tours failed.", "detail": str(e)}}, 500


def get_tour_by_id(tour_id):
    tour = Tour.query.get(tour_id)
    if not tour:
        return {"error": {"fa": "تور پیدا نشد.", "en": "Tour not found."}}, 404
    return tour.to_dict(), 200


def delete_tour(tour_id):
    tour = Tour.query.get(tour_id)
    if not tour:
        return {"error": {"fa": "تور یافت نشد.", "en": "Tour not found."}}, 404
    try:
        db.session.delete(tour)
        db.session.commit()
        return {"message": {"fa": "تور با موفقیت حذف شد.", "en": "Tour deleted successfully."}}, 204
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "حذف تور با خطا مواجه شد.", "en": "Failed to delete tour.", "detail": str(e)}}, 500


def update_tour(tour_id, data):
    tour = Tour.query.get(tour_id)
    if not tour:
        return {"error": {"fa": "تور یافت نشد.", "en": "Tour not found."}}, 404

    try:
        updated = False
        for key, value in data.items():
            if not hasattr(tour, key):
                continue

            if key == "title":
                if not value or not str(value).strip():
                    return {"error": {"fa": "عنوان نامعتبر است.", "en": "Invalid title."}}, 400
                tour.title = str(value).strip()
                updated = True

            elif key == "start_date":
                tour.start_date = isoparse(value) if value else None
                updated = True

            elif key in ("required_items", "facilities"):
                err, lst = _validate_list_of_strings(value, key)
                if err: return err
                setattr(tour, key, lst)
                updated = True

            elif key == "gallery_images":
                err, gi = _validate_gallery(value)
                if err: return err
                tour.gallery_images = gi
                updated = True

            elif key in ("latitude", "longitude"):
                err, num = _as_float(value, key)
                if err: return err
                setattr(tour, key, num)
                updated = True

            elif key == "destination_id":
                if value:
                    if not Destination.query.get(value):
                        return {"error": {"fa": "مقصد یافت نشد", "en": "Destination not found"}}, 400
                tour.destination_id = value  # allow null to clear link
                updated = True

            else:
                setattr(tour, key, value)
                updated = True

        if not updated:
            return {"error": {"fa": "فیلدی برای به‌روزرسانی یافت نشد.", "en": "No valid fields to update."}}, 400

        db.session.commit()
        return {"message": {"fa": "تور با موفقیت به‌روزرسانی شد.", "en": "Tour updated successfully."}}, 202

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "به‌روزرسانی با خطا مواجه شد.", "en": "Update failed.", "detail": str(e)}}, 500


def get_all_tours_base_on_users(page=1, page_size=10, user_id=None, filters=None):
    try:
        query = Tour.query
        filter_clauses = []

        if filters:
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
            if filters.get("price_from"):
                filter_clauses.append(Tour.price >= filters["price_from"])
            if filters.get("price_to"):
                filter_clauses.append(Tour.price <= filters["price_to"])

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Tour.created_at.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        result = [t.to_dict() for t in pagination.items]

        # favorites flag (if user provided)
        if user_id:
            liked_ids = {
                row[0] for row in
                db.session.query(user_favorite_tours.c.tour_id)
                .filter(user_favorite_tours.c.user_id == user_id)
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
        return {"error": {"fa": "دریافت تورها با خطا مواجه شد.", "en": "Fetch tours failed.", "detail": str(e)}}, 500
