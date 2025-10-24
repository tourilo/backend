import uuid
from app.extensions import db


class Tour(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    start_date = db.Column(db.DateTime(timezone=True), nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)
    duration_nights = db.Column(db.Integer, nullable=False)
    group_size = db.Column(db.Integer, nullable=True)
    difficulty = db.Column(db.String(50), nullable=True)
    difficulty_description = db.Column(db.String(255), nullable=True)
    transportation = db.Column(db.String(255), nullable=True)
    settlement = db.Column(db.String(255), nullable=True)
    origin = db.Column(db.String(255), nullable=True)
    destination = db.Column(db.String(255), nullable=True)
    rating = db.Column(db.Float, nullable=True)
    rating_count = db.Column(db.Integer, nullable=True)
    number_of_reviews = db.Column(db.Integer, nullable=True)
    difficulty_level = db.Column(db.String(255), nullable=True)
    transport = db.Column(db.String(255), nullable=True)
    accommodation = db.Column(db.String(255), nullable=True)
    main_image_url = db.Column(db.String(512), nullable=True)
    gallery_images = db.Column(db.JSON, nullable=True)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    required_items = db.Column(db.JSON, nullable=True)
    facilities = db.Column(db.JSON, nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    category = db.Column(db.String(255), nullable=True)
    tour_category = db.Column(db.String(255), nullable=True)
    price = db.Column(db.String(100), nullable=True)
    count_of_comments = db.Column(db.Integer, nullable=True, default=0)
    destination_id = db.Column(
        db.String(36),
        db.ForeignKey("destination.id"),
        nullable=True
    )
    button_link = db.Column(db.String(1000), nullable=True)
    button_name = db.Column(db.String(255), nullable=True)


    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), onupdate=db.func.now())

    destination_ref = db.relationship("Destination", backref="tours", lazy="joined")

    def __repr__(self):
        return f"<Tour {self.title} | {self.duration_days}d/{self.duration_nights}n | ID: {self.id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "duration_days": self.duration_days,
            "duration_nights": self.duration_nights,
            "group_size": self.group_size,
            "difficulty": self.difficulty,
            "difficulty_description": self.difficulty_description,
            "transportation": self.transportation,
            "settlement": self.settlement,
            "origin": self.origin,
            "destination": self.destination,
            "rating": self.rating,
            "rating_count": self.rating_count,
            "number_of_reviews": self.number_of_reviews,
            "difficulty_level": self.difficulty_level,
            "transport": self.transport,
            "accommodation": self.accommodation,
            "main_image_url": self.main_image_url,
            "gallery_images": self.gallery_images,
            "enabled": self.enabled,
            "required_items": self.required_items,
            "facilities": self.facilities,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "destination_id": self.destination_id,
            "category": self.category,
            "price": self.price,
            "tour_category": self.tour_category,
            "count_of_comments": self.count_of_comments,
            "button_link": self.button_link,
            "button_name": self.button_name,
        }
