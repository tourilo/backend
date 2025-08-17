import uuid
from app.extensions import db


class Destination(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    main_image_url = db.Column(db.String(512), nullable=True)
    gallery_images = db.Column(db.JSON, nullable=True)  # list of URLs
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    required_items = db.Column(db.JSON, nullable=True)
    facilities = db.Column(db.JSON, nullable=True)

    def __repr__(self):
        return f"<Destination {self.title} | {self.latitude}, {self.longitude} | ID: {self.id}>"

    def to_dict(self):
        return {
            "id": self.id,
            "main_image_url": self.main_image_url,
            "gallery_images": self.gallery_images,
            "title": self.title,
            "description": self.description,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "required_items": self.required_items,
            "facilities": self.facilities
        }
