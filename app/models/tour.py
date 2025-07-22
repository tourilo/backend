import uuid
from app.extensions import db


class Tour(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Float, nullable=False)
    number_of_reviews = db.Column(db.Integer, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    duration_nights = db.Column(db.Integer, nullable=False)
    group_size = db.Column(db.Integer, nullable=False)
    difficulty_level = db.Column(db.String(255),nullable=False)
    transport = db.Column(db.String(255), nullable=False)
    accommodation = db.Column(db.String(255), nullable=False)
    origin = db.Column(db.String(255), nullable=False)
    destination = db.Column(db.String(255), nullable=False)
    main_image_url = db.Column(db.String(512), nullable=True)
    gallery_images = db.Column(db.JSON, nullable=True)
