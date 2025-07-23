import uuid
from app.extensions import db


class HomePageSection(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    hero_title = db.Column(db.String(255), nullable=False)
    hero_subtitle = db.Column(db.String(255), nullable=False)
    hero_bold_key = db.Column(db.String(255), nullable=True)
    introduce_title = db.Column(db.String(255), nullable=False)
    introduce_subtitle = db.Column(db.String(255), nullable=False)

    def __repr__(self):
        return f"<HomePageSection {self.section_key} - {self.title}>"

    def to_dict(self):
        return {
            "id": self.id,
            "page": self.page,
            "section_key": self.section_key,
            "title": self.title,
            "subtitle": self.subtitle,
            "description": self.description,
            "is_active": self.is_active,
            "order": self.order
        }
