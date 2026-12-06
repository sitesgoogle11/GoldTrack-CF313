"""Live prices, history and analysis as JSON."""
from flask import Blueprint, jsonify, request

from services.analysis import analyse
from services.gold import gold_service
from utils.validation import ValidationError, to_int, to_karat

prices_api = Blueprint("prices_api", __name__, url_prefix="/api")


@prices_api.get("/prices")
def prices():
    return jsonify(gold_service.current_prices())


@prices_api.post("/prices/refresh")
def refresh():
    ok = gold_service.refresh()
    payload = gold_service.current_prices()
    payload["refreshed"] = ok
    return jsonify(payload), (200 if ok else 503)


@prices_api.get("/history")
def history():
    try:
        karat = to_karat(request.args.get("karat", 21))
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    days = to_int(request.args.get("days"), "days", 7, 1, 365)
    return jsonify(gold_service.history(karat, days))


@prices_api.get("/analysis")
def analysis():
    try:
        karat = to_karat(request.args.get("karat", 21))
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    return jsonify(analyse(karat))
