"""Market analysis: numbers first, plain statements second, no forecasts."""
from services.gold import gold_service


def analyse(karat: int) -> dict:
    day = gold_service.history(karat, 1)["stats"]
    week = gold_service.history(karat, 7)["stats"]
    month = gold_service.history(karat, 30)["stats"]
    current = gold_service.price_of(karat)
    out = {
        "karat": karat,
        "current": current,
        "day": day,
        "week": week,
        "month": month,
        "statements": [],
    }
    if not month or not current:
        out["statements"] = ["Not enough stored price history yet. The service stores every "
                             "update, so this page fills in as prices come in."]
        return out

    vs_avg = (current - month["avg"]) / month["avg"] * 100
    volatility = (month["high"] - month["low"]) / month["avg"] * 100
    out["vs_avg_pct"] = round(vs_avg, 2)
    out["volatility_pct"] = round(volatility, 2)
    out["volatility_label"] = ("High" if volatility >= 8 else "Moderate" if volatility >= 3 else "Low")

    above = "above" if vs_avg >= 0 else "below"
    out["statements"] = [
        f"{karat}K gold is currently {abs(vs_avg):.1f}% {above} its 30-day average of "
        f"{month['avg']:,.2f} EGP per gram.",
        f"Over the last 30 days the price ranged between {month['low']:,.2f} and "
        f"{month['high']:,.2f} EGP, a {volatility:.1f}% spread ({out['volatility_label'].lower()} volatility).",
        f"The weekly change is {week['change_pct']:+.2f}% and the monthly change is "
        f"{month['change_pct']:+.2f}%." if week else "Weekly history is still building.",
    ]
    return out
