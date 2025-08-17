from sqlalchemy import func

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

        # Check for existing draft (-1) for this exam/user/question
        draft = (
            db.session.query(Answer)
            .filter(
                Answer.exam_id == exam_id,
                Answer.user_id == user_id,
                Answer.question_id == question_id,
                Answer.attempt_no == -1
            )
            .order_by(Answer.id.desc())  # in case multiple drafts slipped in
            .first()
        )

        if draft:
            # Update existing draft
            draft.answer = answer_text
            db.session.commit()

            return {
                "message": {"en": "Answer updated", "fa": "پاسخ به‌روزرسانی شد"},
                "id": draft.id
            }, 200

        ans = Answer(
            exam_id=exam_id,
            question_id=question_id,
            user_id=user_id,
            answer=answer_text,
            attempt_no=-1,
            question_title=question_title
        )
        db.session.add(ans)
        db.session.commit()

        return {
            "message": {"en": "Answer saved", "fa": "پاسخ ذخیره شد"},
            "id": ans.id
        }, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"en": "Save failed", "fa": "ذخیره ناموفق بود", "detail": str(e)}}, 500


def get_latest_answers_for_user(user_id):
    # 1) Find default exam
    exam = Examination.query.filter_by(default_examination=True).first()
    if exam is None:
        return {"error": {"en": "No Default Exam Exist", "fa": "آزمون پیش فرض وجود ندارد"}}, 500
    exam_id = exam.id

    # 2) Global max attempt for this user in the default exam
    global_max_attempt = (
        db.session.query(func.max(Answer.attempt_no))
        .filter(Answer.exam_id == exam_id, Answer.user_id == user_id)
        .scalar()
    )

    if global_max_attempt is None:
        # No answers at all
        total_questions = db.session.query(
            func.count(examination_question.c.question_id)
        ).filter(
            examination_question.c.examination_id == exam_id
        ).scalar() or 0

        return {
            "attempt_no": None,
            "answers": [],
            "total_questions": total_questions,
            "count_of_answer": 0,
            "is_filled": False
        }, 200

    # 3) Fetch ONLY answers at that global max attempt
    rows = (
        db.session.query(Answer)
        .filter(
            Answer.exam_id == exam_id,
            Answer.user_id == user_id,
            Answer.attempt_no == global_max_attempt
        )
        .all()
    )

    # 4) Counts
    total_questions = db.session.query(
        func.count(examination_question.c.question_id)
    ).filter(
        examination_question.c.examination_id == exam_id
    ).scalar() or 0

    # Use DISTINCT question count at this attempt to be robust
    answered_questions = (
            db.session.query(func.count(func.distinct(Answer.question_id)))
            .filter(
                Answer.exam_id == exam_id,
                Answer.user_id == user_id,
                Answer.attempt_no == global_max_attempt
            )
            .scalar() or 0
    )

    is_filled = total_questions > 0 and answered_questions >= total_questions

    if is_filled:
        return {
            "attempt_no": global_max_attempt,
            "answers": [],
            "total_questions": total_questions,
            "count_of_answer": answered_questions,
            "is_filled": is_filled
        }, 200

    return {
        "attempt_no": global_max_attempt,
        "answers": [r.to_dict() for r in rows],
        "total_questions": total_questions,
        "count_of_answer": answered_questions,
        "is_filled": is_filled
    }, 200


def get_latest_attempt_answers_for_user(user_id, exam_id=None):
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

    rows_query = db.session.query(Answer).filter(
        Answer.user_id == user_id,
        Answer.attempt_no == global_max_attempt
    )
    if exam_id:
        rows_query = rows_query.filter(Answer.exam_id == exam_id)

    rows = rows_query.all()

    return {
        "attempt_no": global_max_attempt,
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


def finish_exam(exam_id, user_id):
    try:
        # 1) Validate exam
        exam = Examination.query.get(exam_id)
        if not exam:
            return {"error": {"en": "Exam not found", "fa": "آزمون یافت نشد"}}, 404

        # 2) Fetch all draft answers (attempt_no == -1) for this user & exam
        drafts = (
            db.session.query(Answer)
            .filter(
                Answer.exam_id == exam_id,
                Answer.user_id == user_id,
                Answer.attempt_no == -1
            )
            .all()
        )

        total_questions = db.session.query(
            func.count(examination_question.c.question_id)
        ).filter(
            examination_question.c.examination_id == exam_id
        ).scalar() or 0

        if total_questions != len(drafts):
            return {
                "message": {
                    "en": "Exam Not Complete",
                    "fa": "به تمام سوالات پاسخ داده نشده است"
                }
            }, 400

        # 2) Compute next GLOBAL attempt number (ignore drafts)
        #    We only consider attempts >= 0 to avoid -1 affecting the max
        current_max = (
            db.session.query(func.max(Answer.attempt_no))
            .filter(
                Answer.exam_id == exam_id,
                Answer.user_id == user_id,
                Answer.attempt_no >= 0
            )
            .scalar()
        )
        next_attempt_no = (current_max or 0) + 1

        # 3) Promote all drafts to this next attempt number
        for a in drafts:
            a.attempt_no = next_attempt_no

        db.session.commit()

        return {
            "message": {
                "en": "Exam finished successfully",
                "fa": "آزمون با موفقیت نهایی شد"
            }
        }, 200

    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "en": "Finish exam failed",
                "fa": "نهایی‌سازی آزمون ناموفق بود",
                "detail": str(e)
            }
        }, 500
