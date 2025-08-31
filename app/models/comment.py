import uuid
from datetime import datetime
from app.models.user import User
from app.extensions import db


class Comment(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.String(36), nullable=False)
    validate = db.Column(db.Boolean, default=False)
    check = db.Column(db.Boolean, default=False)
    text = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<Comment {self.id} | Entity: {self.entity_type}({self.entity_id})>"

    def to_dict(self):
        user = User.query.get(self.user_id)
        profile_image = None
        full_name = None
        if user:
            first = (user.first_name or "").strip()
            last = (user.last_name or "").strip()
            full_name = " ".join(part for part in (first, last) if part)
            profile_image = user.profile_image or None

        return {
            "id": self.id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "validate": self.validate,
            "text": self.text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "profile_image": profile_image,
            "full_name": full_name,
            "check": self.check,
        }
