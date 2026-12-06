"""Admin dashboard page (server-rendered; actions go through /api/admin/*)."""
from flask import Blueprint, render_template

from models import AdminLog, Alert, Holding, User, db
from services.gold import gold_service
from utils.security import page_admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@page_admin_required
def index():
    logs = AdminLog.query.order_by(AdminLog.created_at.desc()).limit(10).all()
    return render_template(
        "admin.html",
        stats={
            "users": db.session.query(User).count(),
            "active_users": db.session.query(User).filter_by(is_active_user=True).count(),
            "holdings": db.session.query(Holding).count(),
            "alerts": db.session.query(Alert).count(),
            "triggered": db.session.query(Alert).filter_by(status="triggered").count(),
        },
        users=[u.to_dict() for u in User.query.order_by(User.created_at.desc()).limit(50).all()],
        status=gold_service.status(),
        logs=[{"action": l.action, "target": l.target,
               "at": l.created_at.isoformat() + "Z"} for l in logs],
    )
