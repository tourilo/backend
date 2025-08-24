from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import select, and_, insert, update, delete
from app.extensions import db
from app.models.plan import Plan
from app.models.tour import Tour
from app.models.user import user_entity_ratings

# --- Helpers ---
SUPPORTED_ENTITY_TYPES = {
    "plan": Plan,
    "tour": Tour,
    # add "destination": Destination, ... if/when needed
}


def normalize_rate(value):
    """
    Clamp to [0,5], keep only one decimal (round half up).
    """
    try:
        val = float(value)
    except Exception:
        return None
    val = max(0.0, min(5.0, val))
    # one decimal, half-up
    dec = Decimal(str(val)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return float(dec)


def load_entity(entity_type: str, entity_id: str):
    et = (entity_type or "").strip().lower()
    Model = SUPPORTED_ENTITY_TYPES.get(et)
    if not Model:
        return None, {
            "error": {"en": "Unsupported entity_type", "fa": "entity_type پشتیبانی نمی‌شود"},
            "supported": list(SUPPORTED_ENTITY_TYPES.keys())
        }, 400
    obj = Model.query.get(entity_id)
    if not obj:
        return None, {
            "error": {"en": "Entity not found", "fa": "موردی با این شناسه یافت نشد"}
        }, 404
    return (et, obj), None, None


def safe_counts(avg, cnt):
    """
    Normalize nullable rating/rating_count from DB.
    """
    if avg is None:
        avg = 0.0
    if cnt is None:
        cnt = 0
    return float(avg), int(cnt)


# --- Public API ---
def upsert_rating(user_id: str, entity_type: str, entity_id: str, rate):
    # validate
    r = normalize_rate(rate)
    if r is None:
        return {"error": {"en": "Invalid rating", "fa": "امتیاز نامعتبر است"}}, 400

    (et, entity), err, code = load_entity(entity_type, entity_id)
    if err:
        return err, code

    # Check if this user already rated this entity
    stmt_sel = (
        select(user_entity_ratings.c.rate)
        .where(
            and_(
                user_entity_ratings.c.user_id == user_id,
                user_entity_ratings.c.entity_type == et,
                user_entity_ratings.c.entity_id == entity_id,
            )
        )
        .limit(1)
    )
    old_rate = db.session.execute(stmt_sel).scalar()

    current_avg, current_cnt = safe_counts(entity.rating, entity.rating_count)

    if old_rate is None:
        # INSERT new rating
        db.session.execute(
            insert(user_entity_ratings).values(
                user_id=user_id,
                entity_type=et,
                entity_id=entity_id,
                rate=r
            )
        )
        new_cnt = current_cnt + 1
        new_avg_raw = ((current_avg * current_cnt) + r) / new_cnt if new_cnt > 0 else r
        new_avg = normalize_rate(new_avg_raw)  # keep one decimal
        entity.rating = new_avg
        entity.rating_count = new_cnt
    else:
        # UPDATE existing rating
        db.session.execute(
            update(user_entity_ratings)
            .where(
                and_(
                    user_entity_ratings.c.user_id == user_id,
                    user_entity_ratings.c.entity_type == et,
                    user_entity_ratings.c.entity_id == entity_id,
                )
            )
            .values(rate=r)
        )
        # Recompute average keeping the same count
        cnt = max(current_cnt, 1)  # safety: if DB inconsistent
        new_avg_raw = ((current_avg * cnt) - float(old_rate) + r) / cnt
        new_avg = normalize_rate(new_avg_raw)
        entity.rating = new_avg
        entity.rating_count = cnt

    try:
        db.session.commit()
        return {
            "message": {"en": "Rating saved", "fa": "امتیاز ثبت شد"},
            "entity_type": et,
            "entity_id": entity_id,
            "user_rate": r,
            "rating": float(entity.rating) if entity.rating is not None else None,
            "rating_count": int(entity.rating_count) if entity.rating_count is not None else 0
        }, 200
    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Failed to save rating", "fa": "ذخیره امتیاز ناموفق بود"}
        }, 500


def get_user_and_entity_rating(user_id: str, entity_type: str, entity_id: str):
    (et, entity), err, code = load_entity(entity_type, entity_id)
    if err:
        return err, code

    stmt = (
        select(user_entity_ratings.c.rate)
        .where(
            and_(
                user_entity_ratings.c.user_id == user_id,
                user_entity_ratings.c.entity_type == et,
                user_entity_ratings.c.entity_id == entity_id
            )
        )
        .limit(1)
    )
    user_rate = db.session.execute(stmt).scalar()
    avg, cnt = safe_counts(entity.rating, entity.rating_count)

    return {
        "entity_type": et,
        "entity_id": entity_id,
        "user_rate": float(user_rate) if user_rate is not None else None,
        "rating": float(avg) if avg is not None else None,
        "rating_count": int(cnt)
    }, 200


def delete_user_rating(user_id: str, entity_type: str, entity_id: str):
    (et, entity), err, code = load_entity(entity_type, entity_id)
    if err:
        return err, code

    # fetch old
    stmt_sel = (
        select(user_entity_ratings.c.rate)
        .where(
            and_(
                user_entity_ratings.c.user_id == user_id,
                user_entity_ratings.c.entity_type == et,
                user_entity_ratings.c.entity_id == entity_id,
            )
        )
        .limit(1)
    )
    old_rate = db.session.execute(stmt_sel).scalar()
    if old_rate is None:
        return {"message": {"en": "No rating to delete", "fa": "امتیازی یافت نشد"}}, 200

    # delete
    db.session.execute(
        delete(user_entity_ratings)
        .where(
            and_(
                user_entity_ratings.c.user_id == user_id,
                user_entity_ratings.c.entity_type == et,
                user_entity_ratings.c.entity_id == entity_id,
            )
        )
    )

    # update aggregate
    current_avg, current_cnt = safe_counts(entity.rating, entity.rating_count)
    if current_cnt <= 1:
        entity.rating = 0
        entity.rating_count = 0
    else:
        new_cnt = current_cnt - 1
        new_avg_raw = ((current_avg * current_cnt) - float(old_rate)) / new_cnt
        entity.rating = normalize_rate(new_avg_raw)
        entity.rating_count = new_cnt

    try:
        db.session.commit()
        return {
            "message": {"en": "Rating removed", "fa": "امتیاز حذف شد"},
            "entity_type": et,
            "entity_id": entity_id,
            "rating": float(entity.rating) if entity.rating is not None else None,
            "rating_count": int(entity.rating_count) if entity.rating_count is not None else 0
        }, 200
    except Exception:
        db.session.rollback()
        return {
            "error": {"en": "Failed to remove rating", "fa": "حذف امتیاز ناموفق بود"}
        }, 500
