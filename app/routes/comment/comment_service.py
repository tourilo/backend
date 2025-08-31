from sqlalchemy import and_

from app.extensions import db
from app.models.comment import Comment
from app.models.tour import Tour
from app.models.user import User


def create_comment(data, user_id):
    user = User.query.get(user_id)
    if not user:
        return {"error": {"en": "User not found", "fa": "کاربر یافت نشد"}}, 404

    entity_type = (data.get("entity_type") or "").strip()
    entity_id = (data.get("entity_id") or "").strip()
    text = (data.get("text") or "").strip()

    if not entity_type or not entity_id:
        return {
            "error": {
                "en": "entity_type and entity_id are required",
                "fa": "entity_type و entity_id الزامی هستند"
            }
        }, 400

    comment = Comment(
        entity_type=entity_type,
        entity_id=entity_id,
        text=text,
        user_id=user.id,
    )

    db.session.add(comment)
    try:
        db.session.commit()
        return {
            "message": {"en": "Comment created", "fa": "نظر ثبت شد"},
            "id": comment.id
        }, 201
    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Failed to create comment", "fa": "ایجاد نظر ناموفق بود"}
        }, 500


def get_all_comments(page=1, page_size=10, filters=None):
    try:
        query = Comment.query
        filters = filters or {}
        clauses = []

        if filters.get("entity_type"):
            clauses.append(Comment.entity_type == filters["entity_type"])
        if filters.get("entity_id"):
            clauses.append(Comment.entity_id == filters["entity_id"])

        # validate can be "true"/"false"/"1"/"0"
        if "validate" in filters:
            val = str(filters.get("validate")).lower()
            if val in {"true", "1"}:
                clauses.append(Comment.validate.is_(True))
            elif val in {"false", "0"}:
                clauses.append(Comment.validate.is_(False))

        # simple text search
        if filters.get("q"):
            q = f"%{filters['q']}%"
            clauses.append(Comment.text.ilike(q))

        if clauses:
            query = query.filter(and_(*clauses))

        pagination = (
            query.order_by(
                Comment.check.asc(),  # unchecked first
                Comment.validate.asc(),  # then by validate
                Comment.created_at.desc()  # newest first
            )
            .paginate(
                page=page,
                per_page=page_size,
                error_out=False
            )
        )

        return {
            "content": [c.to_dict() for c in pagination.items],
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
        print(e)
        return {
            "error": {"en": "Failed to fetch comment", "fa": "دریافت نظرات ناموفق بود"}
        }, 500


def get_comment_by_id(comment_id):
    comment = Comment.query.get(comment_id)
    if not comment:
        return {
            "error": {"en": "Comment not found", "fa": "نظر یافت نشد"}
        }, 404
    return comment.to_dict(), 200


def update_comment(comment_id, data):
    comment = Comment.query.get(comment_id)
    if not comment:
        return {
            "error": {"en": "Comment not found", "fa": "نظر یافت نشد"}
        }, 404

    try:
        if "text" in data:
            comment.text = (data.get("text") or "").strip()

        if "entity_type" in data:
            comment.entity_type = (data.get("entity_type") or "").strip()

        if "entity_id" in data:
            comment.entity_id = (data.get("entity_id") or "").strip()

        db.session.commit()
        return {
            "message": {"en": "Comment updated", "fa": "نظر به‌روزرسانی شد"}
        }, 202

    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Failed to update comment", "fa": "به‌روزرسانی نظر ناموفق بود"}
        }, 500


def delete_comment(comment_id):
    comment = Comment.query.get(comment_id)
    if not comment:
        return {
            "error": {"en": "Comment not found", "fa": "نظر یافت نشد"}
        }, 404
    try:
        if comment.validate and comment.entity_type == "tour":
            tour = Tour.query.get(comment.entity_id)
            if tour:
                if tour.count_of_comments is None:
                    tour.count_of_comments = 0
                tour.count_of_comments -= 1

        db.session.delete(comment)
        db.session.commit()
        # 204 typically has no body; returning message with 200 is also fine.
        return {
            "message": {"en": "Comment deleted", "fa": "نظر حذف شد"}
        }, 204
    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Failed to delete comment", "fa": "حذف نظر ناموفق بود"}
        }, 500


def verify_comment(comment_id, data):
    comment = Comment.query.get(comment_id)
    if not comment:
        return {
            "error": {"en": "Comment not found", "fa": "نظر یافت نشد"}
        }, 404
    try:
        # convert to bool safely
        validate = data.get("validate")

        if not (validate == comment.validate):
            # if comment is for a Tour and is accepted
            if validate and comment.entity_type == "tour":
                tour = Tour.query.get(comment.entity_id)
                if tour:
                    if tour.count_of_comments is None:
                        tour.count_of_comments = 0
                    tour.count_of_comments += 1

            if not validate and comment.entity_type == "tour":
                tour = Tour.query.get(comment.entity_id)
                if tour:
                    if comment.check:
                        if tour.count_of_comments is None:
                            tour.count_of_comments = 0
                        tour.count_of_comments -= 1

        comment.validate = validate
        comment.check = True
        db.session.commit()
        return {
            "message": {"en": "Comment verified", "fa": "نظر بررسی شد"},
            "comment": comment.to_dict()
        }, 200
    except Exception as e:
        db.session.rollback()
        return {
            "error": {"en": "Failed to verify comment", "fa": "بررسی نظر ناموفق بود"},
            "detail": str(e)
        }, 500


def get_all_valid_comments(page=1, page_size=10, filters=None):
    try:
        query = Comment.query
        filters = filters or {}
        clauses = []

        if filters.get("entity_type"):
            clauses.append(Comment.entity_type == filters["entity_type"])
        if filters.get("entity_id"):
            clauses.append(Comment.entity_id == filters["entity_id"])

        # validate can be "true"/"false"/"1"/"0"
        clauses.append(Comment.validate.is_(True))

        # simple text search
        if filters.get("q"):
            q = f"%{filters['q']}%"
            clauses.append(Comment.text.ilike(q))

        if clauses:
            query = query.filter(and_(*clauses))

        pagination = query.order_by(Comment.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        return {
            "content": [c.to_dict() for c in pagination.items],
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
        print(e)
        return {
            "error": {"en": "Failed to fetch comment", "fa": "دریافت نظرات ناموفق بود"}
        }, 500
