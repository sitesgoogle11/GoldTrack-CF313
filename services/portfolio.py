"""Portfolio maths in one place: rows, totals and profit."""
from models import Holding
from services.gold import gold_service


def rows_for(user):
    prices = {k: gold_service.price_of(k) or 0 for k in (24, 21, 18)}
    return [h.to_dict(prices.get(h.karat)) for h in
            Holding.query.filter_by(user_id=user.id).order_by(Holding.created_at.asc()).all()]


def karat_rows(rows) -> list:
    """One row per karat: how many grams he owns, what they cost, what they are worth now.

    The portfolio table lists pieces; this answers the simpler question "how much
    do I own in each karat, and am I up or down on it?".
    """
    out = []
    for karat in (24, 21, 18):
        sub = [r for r in rows if r["karat"] == karat]
        weight = round(sum(r["weight"] for r in sub), 2)
        invested = round(sum(r["investment"] for r in sub), 2)
        value = round(sum(r["value"] or 0 for r in sub), 2)
        profit = round(value - invested, 2)
        out.append({
            "karat": karat,
            "count": len(sub),
            "weight": weight,
            "investment": invested,
            "value": value,
            "profit": profit,
            "pct": round(profit / invested * 100, 2) if invested else 0.0,
        })
    return out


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
        "karat_rows": karat_rows(rows),
    }
