import enum
import uuid

from app.extensions import db


class QuestionTypeEnum(enum.Enum):
    numeric = "numeric"
    single_choice = "single_choice"
    multiple_choice = "multiple_choice"
    range = "range"
    string = "string"
    date = "date"


class Question(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    question_title = db.Column(db.String(255), nullable=False)
    question_type = db.Column(db.String(100), nullable=False)
    options = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), onupdate=db.func.now())

    def __repr__(self):
        return f"<Question {self.question_title} ({self.question_type}) - ID: {self.id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "question_title": self.question_title,
            "question_type": self.question_type,
            "options": self.options,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
