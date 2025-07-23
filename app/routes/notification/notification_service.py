from app.extensions import db
from app.models.notification import Notification


def create_notification(data):
    try:
        required = ["title", "message", "user_id"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        notification = Notification(
            title=data["title"],
            message=data["message"],
            user_id=data["user_id"],
            is_read=data.get("is_read", False)
        )
        db.session.add(notification)
        db.session.commit()
        return {"message": {"fa": "اعلان ثبت شد", "en": "Notification created"}, "id": notification.id}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در ثبت", "en": "Create failed", "detail": str(e)}}, 500


def get_all_notifications(page=1, page_size=10, filters=None):
    try:
        query = Notification.query

        if filters:
            if filters.get("user_id"):
                query = query.filter(Notification.user_id == filters["user_id"])
            if filters.get("is_read") is not None:
                query = query.filter(Notification.is_read == filters["is_read"])
            if filters.get("title") is not None:
                query = query.filter(Notification.title.like(f"%{filters['title']}%"))
            if filters.get("status") is not None:
                query = query.filter(Notification.status == filters["status"])

        pagination = query.order_by(Notification.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        return {
            "content": [n.to_dict() for n in pagination.items],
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
                "fa": "خطا در دریافت اعلان‌ها",
                "en": "Failed to fetch notifications",
                "detail": str(e)
            }
        }, 500


def get_notification_by_id(notification_id):
    notification = Notification.query.get(notification_id)
    if not notification:
        return {"error": {"fa": "اعلان یافت نشد", "en": "Not found"}}, 404
    return {"notification": notification.to_dict()}, 200


def update_notification(notification_id, data):
    notification = Notification.query.get(notification_id)
    if not notification:
        return {"error": {"fa": "اعلان یافت نشد", "en": "Not found"}}, 404

    try:
        for key, val in data.items():
            if hasattr(notification, key):
                setattr(notification, key, val)
        db.session.commit()
        return {"message": {"fa": "اعلان به‌روزرسانی شد", "en": "Updated"}}, 202
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در بروزرسانی", "en": "Update failed", "detail": str(e)}}, 500


def delete_notification(notification_id):
    notification = Notification.query.get(notification_id)
    if not notification:
        return {"error": {"fa": "اعلان یافت نشد", "en": "Not found"}}, 404
    try:
        db.session.delete(notification)
        db.session.commit()
        return {"message": {"fa": "اعلان حذف شد", "en": "Deleted"}}, 204
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در حذف", "en": "Delete failed", "detail": str(e)}}, 500
