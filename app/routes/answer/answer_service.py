from sqlalchemy import func, and_

from app.extensions import db
from app.models.answer import Answer
from app.models.examination import Examination
from app.models.examination_question import examination_question


def get_next_attempt_no(exam_id, question_id, user_id):
    max_attempt = db.session.query(func.max(Answer.attempt_no)).filter_by(
        exam_id=exam_id, question_id=question_id, user_id=user_id
    ).scalar()
    return (max_attempt or 0) + 1


def save_answer(user_id, data):
    try:

        exam_id = data.get("exam_id")
        question_id = data.get("question_id")
        answer_text = data.get("answer")
        question_title = data.get("question_title")

        if not question_id:
            return {"error": {"en": "question_id is required", "fa": "question_id الزامی است"}}, 400

        if not exam_id:
            return {"error": {"en": "exam_id is required", "fa": "exam_id الزامی است"}}, 400

        if not question_title:
            return {"error": {"en": "question_title is required", "fa": "question_title الزامی است"}}, 400

        if not answer_text:
            return {"error": {"en": "answer_text is required", "fa": "answer_text الزامی است"}}, 400

        attempt_no = get_next_attempt_no(exam_id, question_id, user_id)
        ans = Answer(
            exam_id=exam_id,
            question_id=question_id,
            user_id=user_id,
            answer=answer_text,
            attempt_no=attempt_no,
            question_title=question_title
        )
        db.session.add(ans)
        db.session.commit()
        return {"message": {"en": "Answer saved", "fa": "پاسخ ذخیره شد"}, "id": ans.id, "attempt_no": attempt_no}, 201
    except Exception as e:
        db.session.rollback()
        return {"error": {"en": "Save failed", "fa": "ذخیره ناموفق بود", "detail": str(e)}}, 500


def get_latest_answers_for_user(user_id):
    # Subquery: latest attempt per (exam_id, question_id, user_id)
    exam = Examination.query.filter_by(default_examination=True).first()
    if exam is None:
        return {"error": {"en": "No Default Exam Exist", "fa": "آزمون پیش فرض وجود ندارد"}}, 500
    exam_id = exam.id
    subq = (
        db.session.query(
            Answer.question_id,
            func.max(Answer.attempt_no).label("max_attempt")
        )
        .filter(Answer.exam_id == exam_id, Answer.user_id == user_id)
        .group_by(Answer.question_id)
        .subquery()
    )

    # Join to fetch the full Answer rows
    rows = (
        db.session.query(Answer)
        .join(
            subq,
            and_(
                Answer.question_id == subq.c.question_id,
                Answer.attempt_no == subq.c.max_attempt
            )
        )
        .filter(Answer.exam_id == exam_id, Answer.user_id == user_id)
        .all()
    )

    total_questions = db.session.query(
        func.count(examination_question.c.question_id)
    ).filter(
        examination_question.c.examination_id == exam.id
    ).scalar() or 0

    is_filled = total_questions == len(rows)

    return {
        "answers": [r.to_dict() for r in rows],
        "total_questions": total_questions,
        "count_of_answer": len(rows),
        "is_filled": is_filled
    }, 200


def get_latest_attempt_answers_for_user(user_id, exam_id=None):
    max_attempt_query = db.session.query(func.max(Answer.attempt_no)).filter(
        Answer.user_id == user_id
    )
    if exam_id:
        max_attempt_query = max_attempt_query.filter(Answer.exam_id == exam_id)

    max_attempt = max_attempt_query.scalar()
    if max_attempt is None:
        return {"error": {"en": "No answers found", "fa": "هیچ پاسخی یافت نشد"}}, 404

    rows_query = db.session.query(Answer).filter(
        Answer.user_id == user_id,
        Answer.attempt_no == max_attempt
    )
    if exam_id:
        rows_query = rows_query.filter(Answer.exam_id == exam_id)

    rows = rows_query.all()

    return {
        "attempt_no": max_attempt,
        "count": len(rows),
        "answers": [r.to_dict() for r in rows]
    }, 200


def get_latest_answer_for_question(user_id, question_id):
    exam = Examination.query.filter_by(default_examination=True).first()
    if exam is None:
        return {"error": {"en": "No Default Exam Exist", "fa": "آزمون پیش فرض وجود ندارد"}}, 500
    exam_id = exam.id

    global_max_attempt = (
        db.session.query(func.max(Answer.attempt_no))
        .filter(
            Answer.exam_id == exam_id,
            Answer.user_id == user_id
        )
        .scalar() or 0
    )
    if global_max_attempt is None:
        return {"error": {"en": "No Answer Found", "fa": "پاسخی یافت نشد"}}, 404

    answer = (
        db.session.query(Answer)
        .filter(
            Answer.exam_id == exam_id,
            Answer.user_id == user_id,
            Answer.question_id == question_id,
            Answer.attempt_no == global_max_attempt
        )
        .first()
    )

    if not answer:
        return {
            "attempt_no": global_max_attempt,
            "answer": None
        }, 200

    return {
        "attempt_no": global_max_attempt,
        "answer": answer.to_dict()
    }, 200
