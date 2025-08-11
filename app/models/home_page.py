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
            "hero_title": self.hero_title,
            "hero_subtitle": self.hero_subtitle,
            "hero_bold_key": self.hero_bold_key,
            "introduce_title": self.introduce_title,
            "introduce_subtitle": self.introduce_subtitle
        }
