# app/routes/rating/rating_service.py
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import and_
from app.extensions import db
from app.models.plan import Plan
from app.models.tour import Tour
from app.models.ratings import UserEntityRating

SUPPORTED_ENTITY_TYPES = {
    "plan": Plan,
    "tour": Tour,
    # "destination": Destination, ...
}

def _normalize_rate(value):
    try:
        val = float(value)
    except Exception:
        return None
    val = max(0.0, min(5.0, val))
    # round to one decimal, half-up
    return float(Decimal(str(val)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

def _safe_counts(avg, cnt):
    return (float(avg) if avg is not None else 0.0,
            int(cnt) if cnt is not None else 0)

def _load_entity(entity_type: str, entity_id: str):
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
            "error": {"en": "Entity not found", "fa": "آیتم موردنظر یافت نشد"}
        }, 404
    return (et, obj), None, None


# ---------- Public API ----------
def upsert_rating(user_id: str, entity_type: str, entity_id: str, rate):
    r = _normalize_rate(rate)
    if r is None:
        return {"error": {"en": "Invalid rating", "fa": "امتیاز نامعتبر است"}}, 400

    loaded, err, code = _load_entity(entity_type, entity_id)
    if err:
        return err, code
    et, entity = loaded

    row = (
        db.session.query(UserEntityRating)
        .filter(
            and_(
                UserEntityRating.user_id == user_id,
                UserEntityRating.entity_type == et,
                UserEntityRating.entity_id == entity_id,
            )
        )
        .first()
    )

    current_avg, current_cnt = _safe_counts(entity.rating, entity.rating_count)

    if row is None:
        # create new rating
        row = UserEntityRating(
            user_id=user_id,
            entity_type=et,
            entity_id=entity_id,
            rating=r
        )
        db.session.add(row)
        new_cnt = current_cnt + 1
        new_avg_raw = ((current_avg * current_cnt) + r) / new_cnt if new_cnt > 0 else r
        entity.rating = _normalize_rate(new_avg_raw)
        entity.rating_count = new_cnt
    else:
        # update existing
        old = float(row.rating)
        row.rating = r
        cnt = max(current_cnt, 1)
        new_avg_raw = ((current_avg * cnt) - old + r) / cnt
        entity.rating = _normalize_rate(new_avg_raw)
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
    except Exception as e:
        db.session.rollback()
        return {
            "error": {"en": "Failed to save rating", "fa": "ذخیره امتیاز ناموفق بود"},
            "detail": str(e)
        }, 500


def get_user_and_entity_rating(user_id: str, entity_type: str, entity_id: str):
    loaded, err, code = _load_entity(entity_type, entity_id)
    if err:
        return err, code
    et, entity = loaded

    row = (
        db.session.query(UserEntityRating.rating)
        .filter(
            and_(
                UserEntityRating.user_id == user_id,
                UserEntityRating.entity_type == et,
                UserEntityRating.entity_id == entity_id,
            )
        )
        .first()
    )
    user_rate = row[0] if row else None
    avg, cnt = _safe_counts(entity.rating, entity.rating_count)

    return {
        "entity_type": et,
        "entity_id": entity_id,
        "user_rate": float(user_rate) if user_rate is not None else None,
        "rating": float(avg) if avg is not None else None,
        "rating_count": int(cnt)
    }, 200


def delete_user_rating(user_id: str, entity_type: str, entity_id: str):
    loaded, err, code = _load_entity(entity_type, entity_id)
    if err:
        return err, code
    et, entity = loaded

    row = (
        db.session.query(UserEntityRating)
        .filter(
            and_(
                UserEntityRating.user_id == user_id,
                UserEntityRating.entity_type == et,
                UserEntityRating.entity_id == entity_id,
            )
        )
        .first()
    )
    if not row:
        return {"message": {"en": "No rating to delete", "fa": "امتیازی برای حذف یافت نشد"}}, 200

    old = float(row.rating)
    db.session.delete(row)

    current_avg, current_cnt = _safe_counts(entity.rating, entity.rating_count)
    if current_cnt <= 1:
        entity.rating = None
        entity.rating_count = 0
    else:
        new_cnt = current_cnt - 1
        new_avg_raw = ((current_avg * current_cnt) - old) / new_cnt
        entity.rating = _normalize_rate(new_avg_raw)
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
    except Exception as e:
        db.session.rollback()
        return {
            "error": {"en": "Failed to remove rating", "fa": "حذف امتیاز ناموفق بود"},
            "detail": str(e)
        }, 500
