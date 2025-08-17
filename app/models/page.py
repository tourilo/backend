import uuid
from app.extensions import db


class PageSection(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False)
    sections = db.Column(db.JSON, nullable=True)

    def __repr__(self):
        return f"<PageSection {self.id} - {self.title}>"

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "sections": self.sections
        }
