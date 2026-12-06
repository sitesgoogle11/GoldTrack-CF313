"""Price alerts and the notifications they create."""
from datetime import datetime, timedelta

from models import Alert, Holding, Notification, db


def _notify(user_id: int, title: str, message: str, kind: str = "info") -> None:
    db.session.add(Notification(user_id=user_id, title=title[:140], message=message[:320], kind=kind))


def check_price_alerts(prices: dict) -> int:
    triggered = 0
    for alert in Alert.query.filter_by(status="active").all():
        current = (prices["karats"].get(alert.karat) or {}).get("price")
        if not current:
            continue
        hit = current >= alert.target_price if alert.condition == "above" else current <= alert.target_price
        if not hit:
            continue
        alert.status = "triggered"
        alert.triggered_at = datetime.utcnow()
        arrow = "reached" if alert.condition == "above" else "dropped to"
        _notify(
            alert.user_id,
            f"{alert.karat}K gold {arrow} {alert.target_price:,.0f} EGP",
            f"{alert.karat}K is now {current:,.2f} EGP per gram, which is "
            f"{'at or above' if alert.condition == 'above' else 'at or below'} your target of "
            f"{alert.target_price:,.2f} EGP.",
            kind="alert",
        )
        triggered += 1
    if triggered:
        db.session.commit()
    return triggered


def check_market_moves(prices: dict) -> int:
    """Tell users about a daily move once, not on every 5-minute tick."""
    made = 0
    since = datetime.utcnow() - timedelta(hours=12)
    for karat in (24, 21, 18):
        row = prices["karats"].get(karat) or {}
        pct = row.get("percentage_change") or 0
        if abs(pct) < 1.0:
            continue
        for user_id, in db.session.query(Holding.user_id).distinct().all():
            already = (
                Notification.query.filter(Notification.user_id == user_id,
                                          Notification.kind == "price",
                                          Notification.created_at >= since)
                .first()
            )
            if already:
                continue
            direction = "increased" if pct > 0 else "decreased"
            _notify(user_id, f"{karat}K gold {direction} by {abs(pct):.1f}%",
                    f"The {karat}K price moved {direction} by {abs(pct):.1f}% to "
                    f"{row['price']:,.2f} EGP per gram since the last update.", kind="price")
            made += 1
    if made:
        db.session.commit()
    return made


def check_portfolio_moves(prices: dict) -> int:
    """'Your portfolio increased by 1,250 EGP' style notifications."""
    made = 0
    since = datetime.utcnow() - timedelta(hours=12)
    for user_id, in db.session.query(Holding.user_id).distinct().all():
        holdings = Holding.query.filter_by(user_id=user_id).all()
        if not holdings:
            continue
        value_now = 0.0
        value_before = 0.0
        for h in holdings:
            row = prices["karats"].get(h.karat) or {}
            if not row.get("price"):
                continue
            value_now += h.weight * row["price"]
            value_before += h.weight * (row["price"] - (row.get("change") or 0))
        delta = value_now - value_before
        if abs(delta) < 100:
            continue
        already = (
            Notification.query.filter(Notification.user_id == user_id,
                                      Notification.kind == "portfolio",
                                      Notification.created_at >= since)
            .first()
        )
        if already:
            continue
        verb = "increased" if delta > 0 else "decreased"
        _notify(user_id, f"Your portfolio {verb} by {abs(delta):,.0f} EGP",
                f"Your gold holdings are worth {value_now:,.2f} EGP after the latest price update, "
                f"a change of {delta:+,.2f} EGP.", kind="portfolio")
        made += 1
    if made:
        db.session.commit()
    return made


def run_checks(prices: dict) -> dict:
    return {
        "alerts": check_price_alerts(prices),
        "market": check_market_moves(prices),
        "portfolio": check_portfolio_moves(prices),
    }
