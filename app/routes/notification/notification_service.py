import datetime as dt

from app.extensions import db
from app.models.notification import Notification

ALLOWED_PRIORITIES = {"low", "normal", "high", "urgent"}
ALLOWED_TYPES = {"general", "info", "success", "warning", "error"}


def _parse_iso_datetime(value):
    """
    Parse ISO 8601 datetime strings safely.
    Supports 'Z' suffix by converting to '+00:00'.
    Returns timezone-aware datetime or None.
    """
    if not value:
        return None
    if isinstance(value, dt.datetime):
        return value
    try:
        value = value.replace("Z", "+00:00")
        return dt.datetime.fromisoformat(value)
    except Exception:
        return None


def create_notification(data):
    try:
        # Required fields
        required = ["title", "message", "user_id", "receiver_id"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        # Optional fields & validation
        priority = (data.get("priority") or "normal").lower()
        if priority not in ALLOWED_PRIORITIES:
            return {"error": {"fa": "اولویت نامعتبر است", "en": "Invalid priority"}}, 400

        ntype = (data.get("type") or "general").lower()
        if ntype not in ALLOWED_TYPES:
            return {"error": {"fa": "نوع اعلان نامعتبر است", "en": "Invalid notification type"}}, 400

        notification = Notification(
            title=data["title"],
            message=data["message"],
            sender_id=data["sender_id"],
            receiver_id=data["receiver_id"],
            is_read=bool(data.get("is_read", False)),
            priority=priority,
            type=ntype,
            link=data.get("link")
        )
        db.session.add(notification)
        db.session.commit()
        return {
            "message": {"fa": "اعلان ثبت شد", "en": "Notification created"},
            "id": notification.id
        }, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در ثبت", "en": "Create failed", "detail": str(e)}}, 500


def get_all_notifications(page=1, page_size=10, filters=None):
    try:
        query = Notification.query

        if filters:
            # Sender filter (creator)
            if filters.get("user_id"):
                query = query.filter(Notification.user_id == filters["user_id"])

            # Receiver filter (who should see it)
            if filters.get("receiver_id"):
                query = query.filter(Notification.receiver_id == filters["receiver_id"])

            # Read state
            if filters.get("is_read") is not None:
                # Accept "true"/"false" string or boolean
                val = filters["is_read"]
                if isinstance(val, str):
                    val = val.strip().lower() in {"1", "true", "yes"}
                query = query.filter(Notification.is_read == bool(val))

            # Priority
            if filters.get("priority"):
                query = query.filter(Notification.priority == filters["priority"].lower())

            # Type
            if filters.get("type"):
                query = query.filter(Notification.type == filters["type"].lower())

            # Title search (contains)
            if filters.get("title"):
                query = query.filter(Notification.title.ilike(f"%{filters['title']}%"))

            # Active (not expired) only
            if str(filters.get("active_only")).lower() in {"1", "true", "yes"}:
                now = db.func.now()
                # keep those with no expiry or future expiry
                query = query.filter((Notification.expires_at.is_(None)) | (Notification.expires_at > now))

            # Date range filters
            created_from = _parse_iso_datetime(filters.get("created_from"))
            if created_from:
                query = query.filter(Notification.created_at >= created_from)

            created_to = _parse_iso_datetime(filters.get("created_to"))
            if created_to:
                query = query.filter(Notification.created_at <= created_to)

        # Sort: most recent first; as secondary, urgent first within same timestamp
        # (map priority to weight: urgent>high>normal>low)
        priority_weight = db.case(
            (
                (Notification.priority == "urgent", 4),
                (Notification.priority == "high", 3),
                (Notification.priority == "normal", 2),
            ),
            else_=1
        )
        pagination = query.order_by(Notification.created_at.desc(), priority_weight.desc()).paginate(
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
    return notification.to_dict(), 200


def update_notification(notification_id, data):
    notification = Notification.query.get(notification_id)
    if not notification:
        return {"error": {"fa": "اعلان یافت نشد", "en": "Not found"}}, 404

    # Only allow updating these fields (avoid accidental changes to immutable ids)
    updatable_fields = {
        "title", "message", "is_read", "priority", "type", "link", "expires_at", "receiver_id"
    }

    try:
        for key, val in data.items():
            if key not in updatable_fields:
                continue

            if key == "priority":
                if val is None:
                    continue
                val = str(val).lower()
                if val not in ALLOWED_PRIORITIES:
                    return {"error": {"fa": "اولویت نامعتبر است", "en": "Invalid priority"}}, 400

            if key == "type":
                if val is None:
                    continue
                val = str(val).lower()
                if val not in ALLOWED_TYPES:
                    return {"error": {"fa": "نوع اعلان نامعتبر است", "en": "Invalid notification type"}}, 400

            if key == "expires_at":
                parsed = _parse_iso_datetime(val)
                if val and not parsed:
                    return {
                        "error": {"fa": "قالب تاریخ نامعتبر است", "en": "Invalid datetime format for expires_at"}}, 400
                setattr(notification, key, parsed)
                continue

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
        # If you prefer a pure 204 with no body, return "", 204
        return {"message": {"fa": "اعلان حذف شد", "en": "Deleted"}}, 204
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در حذف", "en": "Delete failed", "detail": str(e)}}, 500
