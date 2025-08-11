from app.models.contact_message import ContactMessage
from app.extensions import db

def create_contact_message(data):
    try:
        message = ContactMessage(
            full_name=data.get("full_name"),
            email=data.get("email"),
            message=data.get("message"),
            submitted_at=db.func.now()
        )
        db.session.add(message)
        db.session.commit()
        return {
            "message": {
                "fa": "پیام شما با موفقیت ثبت شد.",
                "en": "Your message has been successfully submitted."
            }
        }, 201
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "خطا در ثبت پیام.",
                "en": "Failed to submit the message.",
                "detail": str(e)
            }
        }, 500


def get_all_contact_messages(page=1, page_size=10, filters=None):
    try:
        query = ContactMessage.query

        if filters:
            if filters.get("email"):
                query = query.filter(ContactMessage.email.ilike(f"%{filters['email']}%"))
            if filters.get("full_name"):
                query = query.filter(ContactMessage.full_name.ilike(f"%{filters['full_name']}%"))

        pagination = query.order_by(ContactMessage.submitted_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        return {
            "content": [m.to_dict() for m in pagination.items],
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
                "fa": "خطا در دریافت پیام‌ها",
                "en": "Failed to fetch messages",
                "detail": str(e)
            }
        }, 500


def delete_contact_message(message_id):
    msg = ContactMessage.query.get(message_id)
    if not msg:
        return {
            "error": {
                "fa": "پیام یافت نشد.",
                "en": "Message not found."
            }
        }, 404
    db.session.delete(msg)
    db.session.commit()
    return {
        "message": {
            "fa": "پیام با موفقیت حذف شد.",
            "en": "Message successfully deleted."
        }
    }, 200


def get_message_by_id(message_id):
    message = ContactMessage.query.get(message_id)
    if not message:
        return {
            "error": {
                "fa": "پیام یافت نشد.",
                "en": "Message not found."
            }
        }, 404
    return {"message": message.to_dict()}, 200
