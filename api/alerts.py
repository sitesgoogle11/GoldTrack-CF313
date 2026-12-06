"""Price alert CRUD."""
from flask import Blueprint, jsonify, request
from flask_login import current_user

from models import Alert, db
from utils.security import api_login_required
from utils.validation import ValidationError, to_float, to_karat

alerts_api = Blueprint("alerts_api", __name__, url_prefix="/api/alerts")


@alerts_api.get("")
@api_login_required
def list_alerts():
    rows = Alert.query.filter_by(user_id=current_user.id).order_by(Alert.created_at.desc()).all()
    return jsonify([a.to_dict() for a in rows])


@alerts_api.post("")
@api_login_required
def create_alert():
    data = request.get_json(silent=True) or {}
    try:
        karat = to_karat(data.get("karat", 21))
        target = to_float(data.get("target"), "Target price")
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    condition = data.get("condition")
    if condition not in ("above", "below"):
        return jsonify(error="Choose whether the price goes above or below the target."), 400
    alert = Alert(user_id=current_user.id, karat=karat, target_price=target, condition=condition)
    db.session.add(alert)
    db.session.commit()
    return jsonify(alert.to_dict()), 201


@alerts_api.patch("/<int:alert_id>")
@api_login_required
def update_alert(alert_id):
    alert = Alert.query.filter_by(id=alert_id, user_id=current_user.id).first()
    if not alert:
        return jsonify(error="Alert not found."), 404
    data = request.get_json(silent=True) or {}
    if data.get("status") in ("active", "disabled"):
        alert.status = data["status"]
    if data.get("target") is not None:
        try:
            alert.target_price = to_float(data["target"], "Target price")
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
    if data.get("condition") in ("above", "below"):
        alert.condition = data["condition"]
    db.session.commit()
    return jsonify(alert.to_dict())


@alerts_api.delete("/<int:alert_id>")
@api_login_required
def delete_alert(alert_id):
    alert = Alert.query.filter_by(id=alert_id, user_id=current_user.id).first()
    if not alert:
        return jsonify(error="Alert not found."), 404
    db.session.delete(alert)
    db.session.commit()
    return jsonify(ok=True)
