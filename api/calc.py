"""The three calculators. Pure functions over the stored price."""
from flask import Blueprint, jsonify, request

from services.gold import GOLD_POUND_GRAMS, gold_service
from utils.validation import ValidationError, to_float, to_karat

calc_api = Blueprint("calc_api", __name__, url_prefix="/api/calc")


def _price(karat):
    price = gold_service.price_of(karat)
    if not price:
        raise ValidationError("Live price is unavailable right now. Try refreshing in a moment.")
    return price


@calc_api.post("/value")
def value():
    """Gold value = weight x price, plus making charges and fees."""
    try:
        data = request.get_json(silent=True) or {}
        karat = to_karat(data.get("karat", 21))
        weight = to_float(data.get("weight"), "Weight")
        making_pct = to_float(data.get("making_pct") or 0, "Making charge", minimum=0, maximum=100)
        fees = to_float(data.get("fees") or 0, "Additional fees", minimum=0)
        price = _price(karat)
        gold_value = weight * price
        making = gold_value * making_pct / 100
        return jsonify(karat=karat, price=round(price, 2), weight=weight,
                       gold_value=round(gold_value, 2), making=round(making, 2),
                       fees=round(fees, 2), total=round(gold_value + making + fees, 2),
                       pound_equivalent=round(weight / GOLD_POUND_GRAMS, 3) if karat == 21 else None)
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400


@calc_api.post("/budget")
def budget():
    """How much gold can I buy? grams = budget / price."""
    try:
        data = request.get_json(silent=True) or {}
        karat = to_karat(data.get("karat", 21))
        amount = to_float(data.get("budget"), "Budget")
        making_pct = to_float(data.get("making_pct") or 0, "Making charge", minimum=0, maximum=100)
        price = _price(karat)
        before = amount / price
        after = amount / (price * (1 + making_pct / 100))
        return jsonify(karat=karat, price=round(price, 2), budget=round(amount, 2),
                       grams_before=round(before, 2), grams_after=round(after, 2),
                       making_pct=making_pct,
                       pounds_equivalent=round(after / GOLD_POUND_GRAMS, 3) if karat == 21 else None)
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400


@calc_api.post("/profit")
def profit():
    """Profit = current value - investment."""
    try:
        data = request.get_json(silent=True) or {}
        karat = to_karat(data.get("karat", 21))
        weight = to_float(data.get("weight"), "Weight")
        buy_price = to_float(data.get("buy_price"), "Purchase price")
        fees = to_float(data.get("fees") or 0, "Fees", minimum=0)
        price = _price(karat)
        investment = weight * buy_price + fees
        current = weight * price
        profit_value = current - investment
        return jsonify(karat=karat, price=round(price, 2), weight=weight,
                       investment=round(investment, 2), current=round(current, 2),
                       profit=round(profit_value, 2),
                       pct=round(profit_value / investment * 100, 2) if investment else 0)
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
