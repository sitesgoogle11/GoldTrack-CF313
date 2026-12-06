"""Portfolio maths in one place: rows, totals and profit."""
from models import Holding
from services.gold import gold_service


def rows_for(user):
    prices = {k: gold_service.price_of(k) or 0 for k in (24, 21, 18)}
    return [h.to_dict(prices.get(h.karat)) for h in
            Holding.query.filter_by(user_id=user.id).order_by(Holding.created_at.asc()).all()]


def summarise(user) -> dict:
    rows = rows_for(user)
    value = round(sum(r["value"] or 0 for r in rows), 2)
    invested = round(sum(r["investment"] for r in rows), 2)
    profit = round(value - invested, 2)
    return {
        "rows": rows,
        "value": value,
        "investment": invested,
        "profit": profit,
        "pct": round(profit / invested * 100, 2) if invested else 0.0,
        "grams": round(sum(r["weight"] for r in rows), 2),
        "count": len(rows),
        "by_karat": {
            k: round(sum(r["weight"] for r in rows if r["karat"] == k), 2) for k in (24, 21, 18)
        },
    }
