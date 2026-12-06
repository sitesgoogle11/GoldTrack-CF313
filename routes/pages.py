"""Server-rendered pages. Each one gets the prices it needs from the service."""
from datetime import datetime

from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from models import Alert, Notification
from services.analysis import analyse
from services.gold import gold_service
from services.portfolio import summarise
from utils.timefmt import localdt
from utils.units import STANDARD_UNITS, UNIT_GROUPS, units_with_values
from utils.validation import to_int

pages_bp = Blueprint("pages", __name__)


@pages_bp.app_template_filter("localdt")
def _localdt(value, fmt="%Y-%m-%d %H:%M"):
    return localdt(value, fmt)


@pages_bp.app_context_processor
def inject_globals():
    return {
        "prices": gold_service.current_prices(),
        "year": datetime.utcnow().year,
        "karats": (24, 21, 18),
        "units": STANDARD_UNITS,
        "unit_groups": UNIT_GROUPS,
    }


@pages_bp.route("/")
def index():
    return render_template("index.html",
                           history=gold_service.history(21, 7),
                           summary=summarise(current_user) if current_user.is_authenticated else None)


@pages_bp.route("/gold-prices")
def gold_prices():
    rows = {}
    for karat in (24, 21, 18):
        rows[karat] = {
            "price": gold_service.price_of(karat),
            "day": gold_service.daily_change(karat),
            "month": gold_service.history(karat, 30)["stats"],
        }
    return render_template("gold_prices.html", rows=rows, status=gold_service.status(),
                           unit_rows=units_with_values(gold_service.price_of))


@pages_bp.route("/calculator")
def calculator():
    return render_template("calculator.html")


@pages_bp.route("/profit-calculator")
def profit_calculator():
    return render_template("profit_calculator.html")


@pages_bp.route("/portfolio")
@login_required
def portfolio():
    return render_template("portfolio.html", summary=summarise(current_user))


@pages_bp.route("/history")
def history():
    karat = to_int(request.args.get("karat"), "karat", 21, 18, 24)
    if karat not in (18, 21, 24):
        karat = 21
    return render_template("history.html", karat=karat)


@pages_bp.route("/analysis")
def analysis_page():
    karat = to_int(request.args.get("karat"), "karat", 21, 18, 24)
    if karat not in (18, 21, 24):
        karat = 21
    return render_template("analysis.html", analysis=analyse(karat), karat=karat)


@pages_bp.route("/alerts")
@login_required
def alerts():
    rows = Alert.query.filter_by(user_id=current_user.id).order_by(Alert.created_at.desc()).all()
    return render_template("alerts.html", alerts=[a.to_dict() for a in rows])


@pages_bp.route("/dashboard")
@login_required
def dashboard():
    summary = summarise(current_user)
    notifs = (Notification.query.filter_by(user_id=current_user.id)
              .order_by(Notification.created_at.desc()).limit(8).all())
    alerts_rows = (Alert.query.filter_by(user_id=current_user.id, status="active")
                   .order_by(Alert.created_at.desc()).all())
    return render_template("dashboard.html", summary=summary,
                           notifications=[n.to_dict() for n in notifs],
                           alerts=[a.to_dict() for a in alerts_rows],
                           history=gold_service.history(21, 7),
                           analysis=analyse(21))
