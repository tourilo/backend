import uuid

from app.extensions import db
from app.models.examination_question import examination_question


class Examination(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), onupdate=db.func.now())
    default_examination = db.Column(db.Boolean, nullable=False, default=False)

    questions = db.relationship(
        "Question",
        secondary=examination_question,
        backref="examinations",
        order_by=examination_question.c.order_number,
    )

    def __repr__(self):
        return f"<Examination {self.title} (ID: {self.id})>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "questions": [q.to_dict() for q in self.questions],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "default_examination": self.default_examination,
        }
