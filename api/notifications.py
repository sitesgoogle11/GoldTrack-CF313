"""In-app notifications."""
from flask import Blueprint, jsonify, request
from flask_login import current_user

from models import Notification, db
from utils.security import api_login_required

notifications_api = Blueprint("notifications_api", __name__, url_prefix="/api/notifications")


@notifications_api.get("")
@api_login_required
def list_notifications():
    rows = (Notification.query.filter_by(user_id=current_user.id)
            .order_by(Notification.created_at.desc()).limit(30).all())
    unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify(items=[n.to_dict() for n in rows], unread=unread)


@notifications_api.post("/read")
@api_login_required
def mark_read():
    data = request.get_json(silent=True) or {}
    query = Notification.query.filter_by(user_id=current_user.id, is_read=False)
    if data.get("id"):
        query = query.filter_by(id=data["id"])
    updated = query.update({"is_read": True}, synchronize_session=False)
    db.session.commit()
    return jsonify(ok=True, updated=updated)
