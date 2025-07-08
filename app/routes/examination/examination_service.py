from sqlalchemy import and_

from app.extensions import db
from app.models.examination import Examination
from app.models.question import Question


def create_examination(data):
    title = data.get("title")
    question_ids = data.get("question_ids", [])

    if not title:
        return {"error": "Title is required"}, 400

    questions = Question.query.filter(Question.id.in_(question_ids)).all()

    exam = Examination(title=title, questions=questions)
    db.session.add(exam)
    try:
        db.session.commit()
        return {"msg": "Examination created", "id": exam.id}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": str(e)}, 500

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

        pagination = query.order_by(Examination.created_at.desc()).paginate(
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
        return {"error": str(e)}, 500
