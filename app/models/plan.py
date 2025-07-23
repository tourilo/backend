import uuid
from app.extensions import db
from sqlalchemy.dialects.postgresql import JSON  # اگر دیتابیس PostgreSQL است


class Plan(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    duration_nights = db.Column(db.Integer, nullable=False)
    group_size = db.Column(db.Integer, nullable=True)
    difficulty = db.Column(db.String(50), nullable=True)
    transportation = db.Column(db.String(255), nullable=True)
    hotel = db.Column(db.String(255), nullable=True)
    origin = db.Column(db.String(255), nullable=True)
    destination = db.Column(db.String(255), nullable=True)
    rating = db.Column(db.Float, nullable=True)
    rating_count = db.Column(db.Integer, nullable=True)
    number_of_reviews = db.Column(db.Integer, nullable=False)
    difficulty_level = db.Column(db.String(255),nullable=False)
    transport = db.Column(db.String(255), nullable=False)
    accommodation = db.Column(db.String(255), nullable=False)
    main_image_url = db.Column(db.String(512), nullable=True)
    gallery_images = db.Column(db.JSON, nullable=True)
    days = db.Column(JSON, nullable=True)

    def __repr__(self):
        return f"<Plan {self.title}>"
