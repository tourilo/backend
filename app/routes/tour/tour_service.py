from dateutil.parser import isoparse
from sqlalchemy import and_

from app.extensions import db
from app.models.tour import Tour
from app.models.user import user_favorite_tours


def create_tour(data):
    try:
        required_fields = ["title", "description", "start_date", "duration_days", "duration_nights"]
        for field in required_fields:
            if not data.get(field):
                return {
                    "error": {
                        "fa": f"{field} الزامی است.",
                        "en": f"{field} is required."
                    }
                }, 400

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
            difficulty_level=data["difficulty_level"],
            transport=data["transport"],
            accommodation=data["accommodation"],
            main_image_url=data.get("main_image_url"),
            gallery_images=data.get("gallery_images", []),
            enabled=data.get("enabled", True)
        )
        db.session.add(tour)
        db.session.commit()

        return {
            "message": {
                "fa": "تور با موفقیت ایجاد شد.",
                "en": "Tour created successfully."
            },
            "id": tour.id
        }, 201

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "ایجاد تور با خطا مواجه شد.",
                "en": "Create tour failed.",
                "detail": str(e)
            }
        }, 500


def get_all_tours_for_all(page=1, page_size=10, filters=None):
    try:
        query = Tour.query.filter(Tour.enabled.is_(True))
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

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Tour.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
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
        return {
            "error": {
                "fa": "دریافت تورها با خطا مواجه شد.",
                "en": "Fetch tours failed.",
                "detail": str(e)
            }
        }, 500

def get_all_tours_for_update(page=1, page_size=10, filters=None):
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

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Tour.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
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
        return {
            "error": {
                "fa": "دریافت تورها با خطا مواجه شد.",
                "en": "Fetch tours failed.",
                "detail": str(e)
            }
        }, 500



def get_tour_by_id(tour_id):
    tour = Tour.query.get(tour_id)
    if not tour:
        return {
            "error": {
                "fa": "تور پیدا نشد.",
                "en": "Tour not found."
            }
        }, 404

    return tour.to_dict(), 200


def delete_tour(tour_id):
    tour = Tour.query.get(tour_id)
    if not tour:
        return {
            "error": {
                "fa": "تور یافت نشد.",
                "en": "Tour not found."
            }
        }, 404

    try:
        db.session.delete(tour)
        db.session.commit()
        return {
            "message": {
                "fa": "تور با موفقیت حذف شد.",
                "en": "Tour deleted successfully."
            }
        }, 204

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "حذف تور با خطا مواجه شد.",
                "en": "Failed to delete tour.",
                "detail": str(e)
            }
        }, 500


def update_tour(tour_id, data):
    tour = Tour.query.get(tour_id)
    if not tour:
        return {
            "error": {
                "fa": "تور یافت نشد.",
                "en": "Tour not found."
            }
        }, 404

    try:
        updated = False
        for key, value in data.items():
            if hasattr(tour, key):
                setattr(tour, key, value)
                updated = True

        if not updated:
            return {
                "error": {
                    "fa": "فیلدی برای به‌روزرسانی یافت نشد.",
                    "en": "No valid fields to update."
                }
            }, 400

        db.session.commit()
        return {
            "message": {
                "fa": "تور با موفقیت به‌روزرسانی شد.",
                "en": "Tour updated successfully."
            }
        }, 202

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "به‌روزرسانی با خطا مواجه شد.",
                "en": "Update failed.",
                "detail": str(e)
            }
        }, 500


def get_all_tours_base_on_users(page=1, page_size=10, user_id=None, filters=None):
    try:
        query = Tour.query.filter(Tour.enabled.is_(True))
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

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Tour.start_date.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        # Default: no favorites info
        result = [t.to_dict() for t in pagination.items]

        # If we have a user, mark liked tours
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
        return {
            "error": {
                "fa": "دریافت تورها با خطا مواجه شد.",
                "en": "Fetch tours failed.",
                "detail": str(e)
            }
        }, 500
