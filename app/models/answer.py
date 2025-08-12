import uuid
from sqlalchemy import UniqueConstraint, Index
from app.extensions import db


class Answer(db.Model):
    __tablename__ = "answer"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))

    exam_id = db.Column(
        db.String(36),
        db.ForeignKey("examination.id", ondelete="CASCADE"),
        nullable=False
    )
    question_id = db.Column(
        db.String(36),
        db.ForeignKey("question.id", ondelete="CASCADE"),
        nullable=False
    )
    user_id = db.Column(db.String(36), nullable=False)

    # The user's answer (text/JSON). If you store structured data, switch to JSON.
    answer = db.Column(db.Text, nullable=True)
    question_title = db.Column(db.Text, nullable=True)

    # Attempt number: 1, 2, 3, ... (user may answer multiple times)
    attempt_no = db.Column(db.Integer, nullable=False, default=1)

    # Timestamp
    submitted_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    # Optional: track update time when editing answers
    updated_at = db.Column(db.DateTime(timezone=True), onupdate=db.func.now())

    # Relationships (optional, if you want to navigate)
    exam = db.relationship("Examination", backref=db.backref("answers", cascade="all, delete-orphan"))
    question = db.relationship("Question", backref=db.backref("answers", cascade="all, delete-orphan"))

    __table_args__ = (
        UniqueConstraint("exam_id", "question_id", "user_id", "attempt_no", name="uq_answer_attempt"),
        Index("ix_answer_latest_lookup", "exam_id", "user_id", "question_id", "attempt_no"),
        Index("ix_answer_user_exam_time", "user_id", "exam_id", "submitted_at"),
    )

    def __repr__(self):
        return f"<Answer exam={self.exam_id} q={self.question_id} user={self.user_id} attempt={self.attempt_no}>"

    def to_dict(self):
        return {
            "id": self.id,
            "exam_id": self.exam_id,
            "question_id": self.question_id,
            "user_id": self.user_id,
            "answer": self.answer,
            "question_title": self.question_title,
            "attempt_no": self.attempt_no,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
