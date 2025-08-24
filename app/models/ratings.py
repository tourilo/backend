# app/models/user_entity_rating.py
from app.extensions import db

class UserEntityRating(db.Model):
    __tablename__ = "user_entity_ratings"

    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), primary_key=True)
    entity_id = db.Column(db.String(36), primary_key=True)
    entity_type = db.Column(db.String(50), primary_key=True)  # e.g. "plan", "tour"
    rating = db.Column(db.Float, nullable=False, default=0.0)

    def __repr__(self):
        return f"<UserEntityRating user={self.user_id} {self.entity_type}:{self.entity_id} rate={self.rate}>"

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "rate": self.rate,
        }
