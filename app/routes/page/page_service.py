from sqlalchemy import and_

from app.extensions import db
from app.models.page import PageSection


def create_page_section(data):
    try:
        title = data.get("title")
        sections = data.get("sections")

        if not title:
            return {"error": {"fa": "title الزامی است", "en": "title is required"}}, 400
        if not isinstance(sections, dict):
            return {"error": {"fa": "sections باید شیء JSON باشد", "en": "sections must be a JSON object"}}, 400

        section = PageSection(title=title, sections=sections)
        db.session.add(section)
        db.session.commit()

        return {"message": {"fa": "بخش ایجاد شد", "en": "Section created"}, "id": section.id}, 201

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "ایجاد با خطا", "en": "Create failed", "detail": str(e)}}, 500


def get_all_sections(page=1, page_size=10, filters=None):
    try:
        query = PageSection.query
        filter_clauses = []

        if filters:
            if filters.get("title"):
                filter_clauses.append(PageSection.title.ilike(f"%{filters['title']}%"))

        if filter_clauses:
            query = query.filter(and_(*filter_clauses))

        # No created_at column; order by title then id for stable order
        pagination = query.order_by(PageSection.title.asc(), PageSection.id.asc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        result = [{
            "id": s.id,
            "title": s.title,
            "sections": s.sections or {}
        } for s in pagination.items]

        return {
            "content": result,
            "pageable": {
                "page": pagination.page,
                "page_size": pagination.per_page,
                "total_items": pagination.total,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev
            }
        }, 200

    except Exception as e:
        return {
            "error": {
                "fa": "دریافت بخش‌ها با خطا مواجه شد.",
                "en": "Fetch sections failed.",
                "detail": str(e)
            }
        }, 500


def update_page_section(page_id, data):
    section = PageSection.query.get(page_id)
    section.title = data.get("title")
    if not section:
        return {"error": {"fa": "پیدا نشد", "en": "Not found"}}, 404

    try:
        changed = False

        if "title" in data:
            new_title = data.get("title")
            if not new_title:
                return {"error": {"fa": "title نامعتبر است", "en": "Invalid title"}}, 400
            section.title = new_title
            changed = True

        if "sections" in data:
            new_sections = data.get("sections")
            if not isinstance(new_sections, dict):
                return {"error": {"fa": "sections باید شیء JSON باشد", "en": "sections must be a JSON object"}}, 400
            section.sections = new_sections
            changed = True

        if not changed:
            return {"message": {"fa": "تغییری اعمال نشد", "en": "No changes applied"}}, 200

        db.session.commit()
        return {"message": {"fa": "به‌روزرسانی شد", "en": "Updated"}}, 202

    except Exception as e:
        db.session.rollback()
        return {"error": {"fa": "خطا", "en": "Update failed", "detail": str(e)}}, 500
