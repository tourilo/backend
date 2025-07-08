from app.models.question import Question, QuestionTypeEnum
from app.extensions import db


def create_question(data):
    try:
        title = data.get("question_title")
        type_str = data.get("type")
        options = data.get("options", None)

        if not title or not type_str:
            return {"error": "Title and type are required"}, 400

        try:
            question_type = QuestionTypeEnum(type_str)
        except ValueError:
            return {"error": "Invalid question type"}, 400

        if question_type in [QuestionTypeEnum.single_choice, QuestionTypeEnum.multiple_choice]:
            if not options or not isinstance(options, list):
                return {"error": "Options must be a list for choice questions"}, 400

        question = Question(
            question_title=title,
            question_type=question_type,
            options=options
        )

        db.session.add(question)
        db.session.commit()
        return {"msg": "Question created", "id": question.id}, 201

    except Exception as e:
        db.session.rollback()
        return {"error": str(e)}, 500


def get_all_questions(page=1, page_size=10, question_type=None, search=None):
    try:
        query = Question.query

        if question_type:
            try:
                type_enum = QuestionTypeEnum(question_type)
                query = query.filter(Question.question_type == type_enum)
            except ValueError:
                return {"error": "Invalid question_type filter"}, 400

        if search:
            query = query.filter(Question.question_title.ilike(f"%{search}%"))

        pagination = query.order_by(Question.created_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [{
            "id": q.id,
            "question_title": q.question_title,
            "question_type": q.question_type.value,
            "options": q.options,
            "created_at": q.created_at
        } for q in pagination.items]

        return {
            "questions": result,
            "meta": {
                "page": pagination.page,
                "page_size": pagination.per_page,
                "total_items": pagination.total,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev
            }
        }, 200

    except Exception as e:
        return {"error": str(e)}, 500


def get_question_by_id(question_id):
    question = Question.query.get(question_id)
    if not question:
        return {"error": "Question not found"}, 404

    return {
        "id": question.id,
        "question_title": question.question_title,
        "type": question.type.value,
        "options": question.options,
        "created_at": question.created_at
    }, 200
