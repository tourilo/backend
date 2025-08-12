from sqlalchemy import and_

from app.extensions import db
from app.models.examination import Examination
from app.models.question import Question


def create_examination(data):
    title = data.get("title")
    question_ids = data.get("question_ids", [])

    if not title:
        return {
            "error": {
                "en": "Title is required",
                "fa": "عنوان الزامی است"
            }
        }, 400

    questions = Question.query.filter(Question.id.in_(question_ids)).all()

    exam = Examination(title=title, questions=questions)
    db.session.add(exam)
    try:
        db.session.commit()
        return {
            "message": {
                "en": "Examination created",
                "fa": "آزمون ایجاد شد"
            },
            "id": exam.id
        }, 201
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Create examination failed",
                "fa": "ایجاد آزمون ناموفق بود"
            }
        }, 500


def get_all_examinations(page=0, page_size=10, filters=None):
    try:
        query = Examination.query
        filter_clauses = []

        filters = filters or {}

        search = filters.get("title")
        if search:
            filter_clauses.append(Examination.title.ilike(f"%{search}%"))

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(
            Examination.default_examination.desc(),
            Examination.created_at.desc()
        ).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [exam.to_dict() for exam in pagination.items]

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
                "en": "Fetch examination failed",
                "fa": "دریافت آزمون ناموفق بود"
            }
        }, 500


def get_examination_by_id(exam_id):
    exam = Examination.query.get(exam_id)
    if not exam:
        return {
            "error": {
                "en": "Examination not found",
                "fa": "آزمون یافت نشد"
            }
        }, 404
    return exam.to_dict(), 200


def delete_examination(exam_id):
    exam = Examination.query.get(exam_id)
    if not exam:
        return {
            "error": {
                "en": "Examination not found",
                "fa": "آزمون یافت نشد"
            }
        }, 404

    try:
        db.session.delete(exam)
        db.session.commit()
        return {
            "message": {
                "en": "Examination deleted successfully",
                "fa": "آزمون با موفقیت حذف شد"
            }
        }, 204
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Failed to delete examination",
                "fa": "حذف آزمون انجام نشد"
            }
        }, 500


def update_examination(exam_id, data):
    exam = Examination.query.get(exam_id)
    if not exam:
        return {
            "error": {
                "en": "Examination not found",
                "fa": "آزمون یافت نشد"
            }
        }, 404

    try:
        if "title" in data:
            exam.title = data["title"]

        if "question_ids" in data:
            question_ids = data["question_ids"]
            if not isinstance(question_ids, list):
                return {
                    "error": {
                        "en": "question_ids must be a list",
                        "fa": "question_ids باید به صورت فهرست باشد"
                    }
                }, 400

            questions = Question.query.filter(Question.id.in_(question_ids)).all()
            exam.questions = questions

        db.session.commit()
        return {
            "message": {
                "en": "Examination updated successfully",
                "fa": "آزمون با موفقیت به‌روزرسانی شد"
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


def update_default_exam(exam_id):
    try:
        # Find the target examination
        exam = Examination.query.get(exam_id)
        if not exam:
            return {
                "error": {
                    "en": "Examination not found",
                    "fa": "آزمون یافت نشد"
                }
            }, 404

        # Set all existing default_examination to False
        Examination.query.filter_by(default_examination=True).update(
            {Examination.default_examination: False}
        )

        # Set the chosen exam as default
        exam.default_examination = True

        db.session.commit()
        return {
            "message": {
                "en": f"'{exam.title}' is now the default examination",
                "fa": f"«{exam.title}» به عنوان آزمون پیش‌فرض انتخاب شد"
            },
            "id": exam.id
        }, 200

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Failed to update default examination",
                "fa": "به‌روزرسانی آزمون پیش‌فرض انجام نشد"
            }
        }, 500


def get_default_exam():
    try:
        # Try explicit default
        exam = Examination.query.filter_by(default_examination=True).first()
        is_fallback = False

        # Fallback to latest created if no default is set
        if not exam:
            exam = Examination.query.order_by(Examination.created_at.desc()).first()
            is_fallback = True if exam else False

        if not exam:
            return {
                "error": {
                    "en": "No examinations found",
                    "fa": "هیچ آزمونی یافت نشد"
                }
            }, 404

        payload = exam.to_dict()
        payload["is_fallback"] = is_fallback  # tells caller if default wasn’t explicitly set

        return payload, 200

    except Exception as e:
        return {
            "error": {
                "en": "Failed to fetch default examination",
                "fa": "دریافت آزمون پیش‌فرض ناموفق بود",
                "detail": str(e)
            }
        }, 500