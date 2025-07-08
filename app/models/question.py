import enum
from app.extensions import db
import uuid
from sqlalchemy import Enum as SQLEnum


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
    question_type = db.Column(SQLEnum(QuestionTypeEnum), nullable=False)
    options = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, onupdate=db.func.now())
