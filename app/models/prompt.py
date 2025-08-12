import uuid
from datetime import datetime
from app.extensions import db


class Prompt(db.Model):
    __tablename__ = "prompts"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    user_id = db.Column(db.String(36), nullable=True)

    def __repr__(self):
        return f"<Prompt ID={self.id} user_id={self.user_id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "user_id": self.user_id
        }
