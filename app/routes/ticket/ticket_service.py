from app.extensions import db
from app.models.ticket import Ticket


def create_ticket(data):
    try:
        required = ["title", "message", "user_id"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        ticket = Ticket(
            title=data["title"],
            message=data["message"],
            user_id=data["user_id"],
            status=data.get("status", "open"),
            created_at=db.func.now()
        )
        db.session.add(ticket)
        db.session.commit()
        return {"message": {"fa": "تیکت ثبت شد", "en": "Ticket created"}, "id": ticket.id}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در ثبت", "en": "Create failed", "detail": str(e)}}, 500


def get_all_tickets(page=1, page_size=10, filters=None):
    try:
        query = Ticket.query

        if filters:
            if filters.get("user_id"):
                query = query.filter(Ticket.user_id == filters["user_id"])
            if filters.get("status"):
                query = query.filter(Ticket.status == filters["status"])

        pagination = query.order_by(Ticket.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        return {
            "content": [t.to_dict() for t in pagination.items],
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
        return {"error": {"fa": "خطا در دریافت تیکت‌ها", "en": "Fetch failed", "detail": str(e)}}, 500


def get_ticket_by_id(ticket_id):
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"error": {"fa": "تیکت یافت نشد", "en": "Not found"}}, 404
    return  ticket.to_dict(), 200


def update_ticket(ticket_id, data):
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"error": {"fa": "تیکت یافت نشد", "en": "Not found"}}, 404

    try:
        for key, val in data.items():
            if hasattr(ticket, key):
                setattr(ticket, key, val)
        db.session.commit()
        return {"message": {"fa": "تیکت به‌روزرسانی شد", "en": "Updated"}}, 202
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در بروزرسانی", "en": "Update failed", "detail": str(e)}}, 500


def delete_ticket(ticket_id):
    ticket = Ticket.query.get(ticket_id)
    if not ticket:
        return {"error": {"fa": "تیکت یافت نشد", "en": "Not found"}}, 404
    try:
        db.session.delete(ticket)
        db.session.commit()
        return {"message": {"fa": "تیکت حذف شد", "en": "Deleted"}}, 204
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا در حذف", "en": "Delete failed", "detail": str(e)}}, 500
