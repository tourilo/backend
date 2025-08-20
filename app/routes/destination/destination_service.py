from sqlalchemy import and_
from app.extensions import db
from app.models.destination import Destination
from app.models.tour import Tour


def _validate_list_of_strings(value, field_name):
    if value is None:
        return None, None  # means "no change" for updates
    if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
        return {
            "error": {
                "en": f"{field_name} must be a list of strings",
                "fa": f"{field_name} باید فهرستی از رشته‌ها باشد"
            }
        }, 400
    return None, value


def _validate_latlng(val, field_name):
    if val is None:
        return None, None
    try:
        return None, float(val)
    except (TypeError, ValueError):
        return {
            "error": {
                "en": f"{field_name} must be a number",
                "fa": f"{field_name} باید عددی باشد"
            }
        }, 400


def create_destination(data):
    title = (data.get("title") or "").strip()
    if not title:
        return {
            "error": {"en": "Title is required", "fa": "عنوان الزامی است"}
        }, 400

    # Validate optional fields
    err, required_items = _validate_list_of_strings(data.get("required_items"), "required_items")
    if err: return err

    err, facilities = _validate_list_of_strings(data.get("facilities"), "facilities")
    if err: return err

    err, latitude = _validate_latlng(data.get("latitude"), "latitude")
    if err: return err

    err, longitude = _validate_latlng(data.get("longitude"), "longitude")
    if err: return err

    gallery_images = data.get("gallery_images")
    if gallery_images is not None and not isinstance(gallery_images, list):
        return {
            "error": {
                "en": "gallery_images must be a list",
                "fa": "gallery_images باید فهرست باشد"
            }
        }, 400

    destination = Destination(
        title=title,
        description=data.get("description"),
        main_image_url=data.get("main_image_url"),
        gallery_images=gallery_images,
        latitude=latitude,
        longitude=longitude,
        required_items=required_items,
        facilities=facilities,
    )

    db.session.add(destination)
    try:
        db.session.commit()
        return {
            "message": {"en": "Destination created", "fa": "مقصد ایجاد شد"},
            "id": destination.id
        }, 201
    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Create destination failed", "fa": "ایجاد مقصد ناموفق بود"}
        }, 500


def get_all_destinations(page=1, page_size=10, filters=None):
    try:
        query = Destination.query
        filter_clauses = []
        filters = filters or {}

        # Filter by title (search)
        if filters.get("title"):
            filter_clauses.append(Destination.title.ilike(f"%{filters['title']}%"))

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(
            Destination.title.asc(),
            Destination.id.asc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [d.to_dict() for d in pagination.items]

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
        return {
            "error": {"en": "Fetch destinations failed", "fa": "دریافت مقاصد ناموفق بود"}
        }, 500


def get_destination_by_id(dest_id):
    dest = Destination.query.get(dest_id)
    if not dest:
        return {
            "error": {"en": "Destination not found", "fa": "مقصد یافت نشد"}
        }, 404
    # 2) Get plans related to this destination
    page = 1
    page_size = 10

    query = Tour.query.filter_by(destination_id=dest.id)

    pagination = query.order_by(Tour.start_date.desc()).paginate(
        page=page,
        per_page=page_size,
        error_out=False
    )

    plans = [p.to_dict() for p in pagination.items]

    # 3) Combine destination and plans
    response = dest.to_dict()
    response["tours"] = plans
    return response, 200


def delete_destination(dest_id):
    dest = Destination.query.get(dest_id)
    if not dest:
        return {
            "error": {"en": "Destination not found", "fa": "مقصد یافت نشد"}
        }, 404

    try:
        db.session.delete(dest)
        db.session.commit()
        return {
            "message": {"en": "Destination deleted successfully", "fa": "مقصد با موفقیت حذف شد"}
        }, 204
    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Failed to delete destination", "fa": "حذف مقصد انجام نشد"}
        }, 500


def update_destination(dest_id, data):
    dest = Destination.query.get(dest_id)
    if not dest:
        return {
            "error": {"en": "Destination not found", "fa": "مقصد یافت نشد"}
        }, 404

    try:
        changed = False

        if "title" in data:
            new_title = (data.get("title") or "").strip()
            if not new_title:
                return {
                    "error": {"en": "Invalid title", "fa": "عنوان نامعتبر است"}
                }, 400
            dest.title = new_title
            changed = True

        if "description" in data:
            dest.description = data.get("description")
            changed = True

        if "main_image_url" in data:
            dest.main_image_url = data.get("main_image_url")
            changed = True

        if "gallery_images" in data:
            gi = data.get("gallery_images")
            if gi is not None and not isinstance(gi, list):
                return {
                    "error": {"en": "gallery_images must be a list", "fa": "gallery_images باید فهرست باشد"}
                }, 400
            dest.gallery_images = gi
            changed = True

        if "latitude" in data:
            err, lat = _validate_latlng(data.get("latitude"), "latitude")
            if err: return err
            dest.latitude = lat
            changed = True

        if "longitude" in data:
            err, lng = _validate_latlng(data.get("longitude"), "longitude")
            if err: return err
            dest.longitude = lng
            changed = True

        if "required_items" in data:
            err, req_items = _validate_list_of_strings(data.get("required_items"), "required_items")
            if err: return err
            dest.required_items = req_items
            changed = True

        if "facilities" in data:
            err, facs = _validate_list_of_strings(data.get("facilities"), "facilities")
            if err: return err
            dest.facilities = facs
            changed = True

        if not changed:
            return {
                "message": {"en": "No changes applied", "fa": "تغییری اعمال نشد"}
            }, 200

        db.session.commit()
        return {
            "message": {"en": "Destination updated successfully", "fa": "مقصد با موفقیت به‌روزرسانی شد"}
        }, 202

    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Update failed", "fa": "به‌روزرسانی انجام نشد"}
        }, 500


def get_best_destination(page=1, page_size=8):
    try:
        query = Destination.query

        pagination = query.order_by(
            Destination.title.asc(),
            Destination.id.asc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [d.to_dict() for d in pagination.items]

        print(result)

        return result, 200

    except Exception:
        return {
            "error": {"en": "Fetch best destinations failed", "fa": "دریافت بهترین مقاصد ناموفق بود"}
        }, 500
