import uuid
from datetime import datetime

from app.extensions import db


class Comment(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.String(36), nullable=False)
    validate = db.Column(db.Boolean, default=False)
    check = db.Column(db.Boolean, default=False)
    text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    profile_image = db.Column(db.String(300), nullable=True)
    full_name = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<Comment {self.id} | Entity: {self.entity_type}({self.entity_id})>"

    def to_dict(self):
        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "validate": self.validate,
            "text": self.text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "profile_image": self.profile_image,
            "full_name": self.full_name,
            "check": self.check,
        }
