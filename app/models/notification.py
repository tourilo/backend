import uuid

from app.extensions import db


class Notification(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)

    sender_id = db.Column(db.String(36), nullable=False)
    receiver_id = db.Column(db.String(36), nullable=False)

    priority = db.Column(db.String(20), default="normal")
    type = db.Column(db.String(50), default="general")
    link = db.Column(db.String(500), nullable=True)
    is_read = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), onupdate=db.func.now())

    def __repr__(self):
        return f"<Notification {self.title} - To {self.receiver_id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "sender_id": self.sender_id,
            "receiver_id": self.receiver_id,
            "priority": self.priority,
            "type": self.type,
            "link": self.link,
            "is_read": self.is_read,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
