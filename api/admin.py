"""Admin API: stats, users, manual price override, alerts overview."""
from flask import Blueprint, jsonify, request

from models import AdminLog, Alert, Holding, User, db
from services.gold import gold_service
from utils.security import api_admin_required
from utils.validation import ValidationError, to_float

admin_api = Blueprint("admin_api", __name__, url_prefix="/api/admin")


def _log(action, target=None):
    from flask_login import current_user
    db.session.add(AdminLog(admin_id=current_user.id, action=action, target=target))
    db.session.commit()


@admin_api.get("/stats")
@api_admin_required
def stats():
    return jsonify(
        users=db.session.query(User).count(),
        active_users=db.session.query(User).filter_by(is_active_user=True).count(),
        holdings=db.session.query(Holding).count(),
        alerts=db.session.query(Alert).count(),
        triggered=db.session.query(Alert).filter_by(status="triggered").count(),
        api=gold_service.status(),
        prices=gold_service.current_prices(),
    )


@admin_api.get("/users")
@api_admin_required
def users():
    q = (request.args.get("q") or "").strip().lower()
    query = User.query
    if q:
        query = query.filter(db.or_(User.name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%")))
    return jsonify([u.to_dict() for u in query.order_by(User.created_at.desc()).limit(100).all()])


@admin_api.post("/users/<int:user_id>/toggle")
@api_admin_required
def toggle_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify(error="User not found."), 404
    user.is_active_user = not user.is_active_user
    db.session.commit()
    _log("toggle_user", f"{user.email} -> {'active' if user.is_active_user else 'disabled'}")
    return jsonify(user.to_dict())


@admin_api.delete("/users/<int:user_id>")
@api_admin_required
def delete_user(user_id):
    from flask_login import current_user
    if user_id == current_user.id:
        return jsonify(error="You cannot delete your own admin account."), 400
    user = db.session.get(User, user_id)
    if not user:
        return jsonify(error="User not found."), 404
    email = user.email
    db.session.delete(user)
    db.session.commit()
    _log("delete_user", email)
    return jsonify(ok=True)


@admin_api.post("/prices")
@api_admin_required
def manual_price():
    """Manual 24K price for when the provider is down. 21K and 18K are derived."""
    try:
        price24 = to_float((request.get_json(silent=True) or {}).get("price_24k"), "24K price", minimum=100)
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    gold_service.save_prices({24: price24, 21: price24 * 21 / 24, 18: price24 * 18 / 24}, source="manual")
    _log("manual_price", f"24K = {price24:.2f}")
    return jsonify(gold_service.current_prices())


@admin_api.get("/alerts")
@api_admin_required
def alerts_overview():
    rows = Alert.query.order_by(Alert.created_at.desc()).limit(50).all()
    return jsonify([a.to_dict() for a in rows])
