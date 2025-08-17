from sqlalchemy import and_

from app.extensions import db
from app.models.question import Question, QuestionTypeEnum


def create_question(data):
    try:
        title = data.get("question_title")
        type_str = data.get("question_type")
        options = data.get("options", None)

        if not title or not type_str:
            return {
                "error": {
                    "en": "Title and type are required",
                    "fa": "عنوان و نوع الزامی هستند"
                }
            }, 400

        if type_str not in QuestionTypeEnum.__members__ and type_str not in [e.value for e in QuestionTypeEnum]:
            return {
                "error": {
                    "en": "Invalid question type",
                    "fa": "نوع سوال نامعتبر است"
                }
            }, 400

        if type_str in [QuestionTypeEnum.single_choice.value, QuestionTypeEnum.multiple_choice.value,
                        QuestionTypeEnum.range.value]:
            if not options or not isinstance(options, list):
                return {
                    "error": {
                        "en": "Options must be a list for choice questions",
                        "fa": "گزینه‌ها باید برای سوالات چندگزینه‌ای به صورت فهرست باشند"
                    }
                }, 400

        question = Question(
            question_title=title,
            question_type=type_str,
            options=options
        )

        db.session.add(question)
        db.session.commit()
        return {
            "message": {
                "en": "Question created",
                "fa": "سوال ایجاد شد"
            },
            "id": question.id
        }, 201

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Create question failed",
                "fa": "ایجاد سوال ناموفق بود"
            }
        }, 500


def get_all_questions(page=1, page_size=10, filters=None):
    try:
        query = Question.query
        filter_clauses = []

        filters = filters or {}

        q_type = filters.get("question_type")
        if q_type:
            if q_type not in [e.value for e in QuestionTypeEnum]:
                return {
                    "error": {
                        "en": "Invalid question_type filter",
                        "fa": "فیلتر question_type نامعتبر است"
                    }
                }, 400
            filter_clauses.append(Question.question_type == q_type)

        search = filters.get("question_title")
        if search:
            filter_clauses.append(Question.question_title.ilike(f"%{search}%"))

        date_from = filters.get("date_from")
        date_to = filters.get("date_to")
        if date_from:
            filter_clauses.append(Question.created_at >= date_from)
        if date_to:
            filter_clauses.append(Question.created_at <= date_to)

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        pagination = query.order_by(Question.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [q.to_dict() for q in pagination.items]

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
                "en": "Fetch questions failed",
                "fa": "دریافت سوالات ناموفق بود"
            }
        }, 500


def get_question_by_id(question_id):
    question = Question.query.get(question_id)
    if not question:
        return {
            "error": {
                "en": "Question not found",
                "fa": "سوال یافت نشد"
            }
        }, 404

    return question.to_dict(), 200


def delete_question(question_id):
    question = Question.query.get(question_id)
    if not question:
        return {
            "error": {
                "en": "Question not found",
                "fa": "سوال یافت نشد"
            }
        }, 404

    try:
        db.session.delete(question)
        db.session.commit()
        return {
            "message": {
                "en": "Question deleted successfully",
                "fa": "سوال با موفقیت حذف شد"
            }
        }, 204
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Failed to delete question",
                "fa": "حذف سوال انجام نشد"
            }
        }, 500


def update_question(question_id, data):
    question = Question.query.get(question_id)
    if not question:
        return {
            "error": {
                "en": "Question not found",
                "fa": "سوال یافت نشد"
            }
        }, 404

    try:
        updated = False

        if "question_title" in data:
            question.question_title = data["question_title"]
            updated = True

        if "question_type" in data:
            type_str = data["question_type"]
            if type_str not in [e.value for e in QuestionTypeEnum]:
                return {
                    "error": {
                        "en": "Invalid question type",
                        "fa": "نوع سوال نامعتبر است"
                    }
                }, 400
            question.question_type = type_str
            updated = True

        if "options" in data:
            if question.question_type in [QuestionTypeEnum.single_choice.value, QuestionTypeEnum.multiple_choice.value,
                                          QuestionTypeEnum.range.value]:
                if isinstance(data["options"], list):
                    question.options = data["options"]
                    updated = True
                else:
                    return {
                        "error": {
                            "en": "Options must be a list",
                            "fa": "گزینه‌ها باید به صورت فهرست باشند"
                        }
                    }, 400
            else:
                return {
                    "error": {
                        "en": "Options only allowed for choice-type questions",
                        "fa": "گزینه‌ها فقط برای سوالات چندگزینه‌ای مجاز هستند"
                    }
                }, 400

        if not updated:
            return {
                "error": {
                    "en": "No valid fields to update",
                    "fa": "فیلد معتبری برای به‌روزرسانی وجود ندارد"
                }
            }, 400

        db.session.commit()
        return {
            "message": {
                "en": "Question updated successfully",
                "fa": "سوال با موفقیت به‌روزرسانی شد"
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


def get_question_types():
    types = [q_type.value for q_type in QuestionTypeEnum]
    return {"question_types": types}, 200
