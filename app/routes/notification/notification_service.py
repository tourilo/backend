import datetime as dt
from sqlalchemy import case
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
        required = ["title", "message", "sender_id", "receiver_id"]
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
            if filters.get("sender_id"):
                query = query.filter(Notification.sender_id == filters["sender_id"])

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

            # Date range filters
            created_from = _parse_iso_datetime(filters.get("created_from"))
            if created_from:
                query = query.filter(Notification.created_at >= created_from)

            created_to = _parse_iso_datetime(filters.get("created_to"))
            if created_to:
                query = query.filter(Notification.created_at <= created_to)

        # Sort: most recent first; as secondary, urgent first within same timestamp
        # (map priority to weight: urgent>high>normal>low)
        priority_weight = case(
            (Notification.priority == "urgent", 4),
            (Notification.priority == "high", 3),
            (Notification.priority == "normal", 2),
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


def create_bulk_notifications(data):
    """
    Create notifications for multiple receivers in one transaction.
    Expects:
      - title (str), message (str), sender_id (int/str)
      - receiver_ids (list[int|str])
      - optional: priority, type, is_read, link
    """
    try:
        # ---- Required fields
        required = ["title", "message", "sender_id", "receiver_ids"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        if not isinstance(data["receiver_ids"], (list, tuple)) or not data["receiver_ids"]:
            return {"error": {"fa": "فهرست گیرندگان نامعتبر است", "en": "receiver_ids must be a non-empty list"}}, 400

        # ---- Optional fields & validation
        priority = (data.get("priority") or "normal").lower()
        if priority not in ALLOWED_PRIORITIES:
            return {"error": {"fa": "اولویت نامعتبر است", "en": "Invalid priority"}}, 400

        ntype = (data.get("type") or "general").lower()
        if ntype not in ALLOWED_TYPES:
            return {"error": {"fa": "نوع اعلان نامعتبر است", "en": "Invalid notification type"}}, 400

        is_read = bool(data.get("is_read", False))
        link = data.get("link")

        # ---- Normalize receiver_ids (dedupe, drop falsy)
        unique_receivers = [rid for rid in dict.fromkeys(data["receiver_ids"]) if rid]
        if not unique_receivers:
            return {"error": {"fa": "گیرنده معتبر یافت نشد", "en": "No valid receiver_ids"}}, 400

        # ---- Build objects
        notifications = [
            Notification(
                title=data["title"],
                message=data["message"],
                sender_id=data["sender_id"],
                receiver_id=rid,
                is_read=is_read,
                priority=priority,
                type=ntype,
                link=link
            )
            for rid in unique_receivers
        ]

        # ---- Persist (IDs available after commit)
        db.session.add_all(notifications)
        db.session.commit()

        created_ids = [n.id for n in notifications]

        return {
            "message": {"fa": "اعلان‌ها ثبت شدند", "en": "Notifications created"},
            "count": len(created_ids),
            "ids": created_ids
        }, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در ثبت", "en": "Create failed", "detail": str(e)}}, 500


def get_user_notifications(user_id, page=1, page_size=10, filters=None):
    """
    Returns notifications ONLY for the given user (as receiver).
    Sort order: unread first, then newest, then higher priority.
    """
    try:
        if not user_id:
            return {"error": {"fa": "شناسه کاربر الزامی است", "en": "user_id is required"}}, 400

        query = Notification.query.filter(Notification.receiver_id == user_id)

        # Optional extra filters (kept, but receiver_id is enforced to user_id)
        filters = filters or {}

        # Read state filter (optional)
        if filters.get("is_read") is not None:
            val = filters["is_read"]
            if isinstance(val, str):
                val = val.strip().lower() in {"1", "true", "yes"}
            query = query.filter(Notification.is_read == bool(val))

        if filters.get("priority"):
            query = query.filter(Notification.priority == filters["priority"].lower())

        if filters.get("type"):
            query = query.filter(Notification.type == filters["type"].lower())

        if filters.get("title"):
            query = query.filter(Notification.title.ilike(f"%{filters['title']}%"))

        # Date range
        created_from = _parse_iso_datetime(filters.get("created_from"))
        if created_from:
            query = query.filter(Notification.created_at >= created_from)

        created_to = _parse_iso_datetime(filters.get("created_to"))
        if created_to:
            query = query.filter(Notification.created_at <= created_to)

        priority_weight = case(
            (Notification.priority == "urgent", 4),
            (Notification.priority == "high", 3),
            (Notification.priority == "normal", 2),
            else_=1
        )

        pagination = query.order_by(
            Notification.is_read.asc(),
            Notification.created_at.desc(),
            priority_weight.desc()
        ).paginate(page=page, per_page=page_size, error_out=False)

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


def mark_all_notifications_as_read(user_id):
    """
    Mark all unread notifications for a given user as read.
    """
    try:
        if not user_id:
            return {"error": {"fa": "شناسه کاربر الزامی است", "en": "user_id is required"}}, 400

        updated_count = Notification.query.filter(
            Notification.receiver_id == user_id,
            Notification.is_read == False
        ).update({"is_read": True}, synchronize_session=False)

        db.session.commit()

        return {
            "message": {
                "fa": f"{updated_count} اعلان خوانده شد",
                "en": f"{updated_count} notifications marked as read"
            },
            "count": updated_count
        }, 200

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "خطا در بروزرسانی اعلان‌ها",
                "en": "Failed to mark notifications as read",
                "detail": str(e)
            }
        }, 500


def create_notification_for_all_users(data):
    """
    Create a notification for ALL active users in the system.
    Expects:
      - title (str), message (str), sender_id (int/str)
      - optional: priority, type, is_read, link
    """
    try:
        # ---- Required fields
        required = ["title", "message", "sender_id"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        # ---- Optional fields & validation
        priority = (data.get("priority") or "normal").lower()
        if priority not in ALLOWED_PRIORITIES:
            return {"error": {"fa": "اولویت نامعتبر است", "en": "Invalid priority"}}, 400

        ntype = (data.get("type") or "general").lower()
        if ntype not in ALLOWED_TYPES:
            return {"error": {"fa": "نوع اعلان نامعتبر است", "en": "Invalid notification type"}}, 400

        is_read = bool(data.get("is_read", False))
        link = data.get("link")

        # ---- Fetch all user IDs (excluding sender if you want)
        from app.models.user import User  # adjust import if needed
        all_user_ids = [
            u.id for u in User.query.with_entities(User.id).all()
            if u.id != data["sender_id"]  # exclude sender if desired
        ]

        if not all_user_ids:
            return {"error": {"fa": "هیچ کاربری یافت نشد", "en": "No users found"}}, 400

        # ---- Build notifications
        notifications = [
            Notification(
                title=data["title"],
                message=data["message"],
                sender_id=data["sender_id"],
                receiver_id=rid,
                is_read=is_read,
                priority=priority,
                type=ntype,
                link=link
            )
            for rid in all_user_ids
        ]

        # ---- Save
        db.session.add_all(notifications)
        db.session.commit()

        created_ids = [n.id for n in notifications]

        return {
            "message": {"fa": "اعلان برای تمام کاربران ارسال شد", "en": "Notification sent to all users"},
            "count": len(created_ids),
            "ids": created_ids
        }, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در ارسال اعلان‌ها", "en": "Failed to send notifications", "detail": str(e)}}, 500


def get_and_mark_notification_as_read(notification_id, user_id):
    """
    Fetch a single notification for a specific user and mark it as read.
    """
    try:
        if not notification_id or not user_id:
            return {
                "error": {"fa": "شناسه اعلان و کاربر الزامی است", "en": "notification_id and user_id are required"}
            }, 400

        # Fetch the notification belonging to this user
        notification = Notification.query.filter_by(
            id=notification_id,
            receiver_id=user_id
        ).first()

        if not notification:
            return {
                "error": {"fa": "اعلان یافت نشد", "en": "Notification not found"}
            }, 404

        # Mark as read if not already
        if not notification.is_read:
            notification.is_read = True
            db.session.commit()

        return notification.to_dict(), 200

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "خطا در دریافت اعلان",
                "en": "Failed to fetch notification",
                "detail": str(e)
            }
        }, 500


def get_unread_notifications_count(user_id):
    """
    Get the count of unread notifications for a specific user.
    """
    try:
        if not user_id:
            return {"error": {"fa": "شناسه کاربر الزامی است", "en": "user_id is required"}}, 400

        count = Notification.query.filter(
            Notification.receiver_id == user_id,
            Notification.is_read == False
        ).count()

        return {
            "count": count
        }, 200

    except Exception as e:
        return {
            "error": {
                "fa": "خطا در دریافت تعداد اعلان‌های خوانده نشده",
                "en": "Failed to fetch unread notification count",
                "detail": str(e)
            }
        }, 500
