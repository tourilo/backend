from app.extensions import db
from app.models.home_page import HomePageSection


def create_home_section(data):
    try:
        required = ["hero_title", "hero_subtitle", "introduce_title", "introduce_subtitle"]
        for field in required:
            if not data.get(field):
                return {"error": {"fa": f"{field} الزامی است", "en": f"{field} is required"}}, 400

        section = HomePageSection(
            hero_title=data["hero_title"],
            hero_subtitle=data["hero_subtitle"],
            hero_bold_key=data.get("hero_bold_key"),
            introduce_title=data["introduce_title"],
            introduce_subtitle=data["introduce_subtitle"]
        )

        db.session.add(section)
        db.session.commit()

        return {"message": {"fa": "بخش ایجاد شد", "en": "Section created"}, "id": section.id}, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد با خطا", "en": "Create failed", "detail": str(e)}}, 500


def get_all_sections():
    try:
        sections = HomePageSection.query.all()
        return {
            "data": sections[0].to_dict()
        }, 200
    except Exception as e:
        return {"error": {"fa": "دریافت با خطا", "en": "Fetch failed", "detail": str(e)}}, 500


def update_home_section(section_id, data):
    section = HomePageSection.query.get(section_id)
    if not section:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404

    try:
        for key, val in data.items():
            if hasattr(section, key):
                setattr(section, key, val)
        db.session.commit()
        return {"message": {"fa": "به‌روزرسانی شد", "en": "Updated"}}, 202
    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا", "en": "Update failed", "detail": str(e)}}, 500
