"""Portfolio CRUD + CSV / PDF export."""
from datetime import date

from flask import Blueprint, Response, jsonify, request
from flask_login import current_user

from models import Holding, Transaction, db
from services.export import portfolio_csv, portfolio_pdf
from services.portfolio import summarise
from utils.security import api_login_required
from utils.validation import ValidationError, to_float, to_karat

portfolio_api = Blueprint("portfolio_api", __name__, url_prefix="/api/portfolio")


def _payload(data):
    karat = to_karat(data.get("karat", 21))
    weight = to_float(data.get("weight"), "Weight")
    price = to_float(data.get("purchase_price"), "Purchase price")
    fees = to_float(data.get("fees") or 0, "Fees", minimum=0)
    raw_date = data.get("purchase_date") or data.get("date")
    try:
        bought = date.fromisoformat(raw_date) if raw_date else date.today()
    except ValueError:
        raise ValidationError("Purchase date must look like 2026-01-31.")
    return karat, weight, price, fees, bought, (data.get("note") or "")[:120]


@portfolio_api.get("")
@api_login_required
def list_holdings():
    return jsonify(summarise(current_user))


@portfolio_api.post("")
@api_login_required
def add_holding():
    try:
        karat, weight, price, fees, bought, note = _payload(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    holding = Holding(user_id=current_user.id, karat=karat, weight=weight,
                      purchase_price=price, purchase_date=bought, fees=fees, note=note)
    db.session.add(holding)
    db.session.add(Transaction(user_id=current_user.id, kind="buy", karat=karat, weight=weight,
                               price_per_gram=price, total=weight * price + fees, note=note))
    db.session.commit()
    return jsonify(holding=holding.to_dict(), summary=summarise(current_user)), 201


@portfolio_api.patch("/<int:holding_id>")
@api_login_required
def edit_holding(holding_id):
    holding = Holding.query.filter_by(id=holding_id, user_id=current_user.id).first()
    if not holding:
        return jsonify(error="Holding not found."), 404
    try:
        karat, weight, price, fees, bought, note = _payload(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    holding.karat, holding.weight, holding.purchase_price = karat, weight, price
    holding.fees, holding.purchase_date, holding.note = fees, bought, note
    db.session.add(Transaction(user_id=current_user.id, kind="edit", karat=karat, weight=weight,
                               price_per_gram=price, total=weight * price + fees, note=note))
    db.session.commit()
    return jsonify(holding=holding.to_dict(), summary=summarise(current_user))


@portfolio_api.delete("/<int:holding_id>")
@api_login_required
def delete_holding(holding_id):
    holding = Holding.query.filter_by(id=holding_id, user_id=current_user.id).first()
    if not holding:
        return jsonify(error="Holding not found."), 404
    db.session.add(Transaction(user_id=current_user.id, kind="delete", karat=holding.karat,
                               weight=holding.weight, price_per_gram=holding.purchase_price,
                               total=holding.weight * holding.purchase_price, note=holding.note))
    db.session.delete(holding)
    db.session.commit()
    return jsonify(ok=True, summary=summarise(current_user))


@portfolio_api.get("/export.csv")
@api_login_required
def export_csv():
    summary = summarise(current_user)
    body = portfolio_csv(summary["rows"], summary)
    return Response(body, mimetype="text/csv", headers={
        "Content-Disposition": f'attachment; filename="goldtrack-portfolio-{date.today()}.csv"'})


@portfolio_api.get("/export.pdf")
@api_login_required
def export_pdf():
    summary = summarise(current_user)
    if not summary["rows"]:
        return jsonify(error="Add at least one holding before exporting."), 400
    pdf = portfolio_pdf(summary["rows"], summary, current_user)
    return Response(pdf, mimetype="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="goldtrack-portfolio-{date.today()}.pdf"'})
