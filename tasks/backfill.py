"""Seed real market history so the 1M / 6M / 1Y charts have data on day one.

Source: Yahoo Finance COMEX gold futures (GC=F) in USD per ounce, converted
with the live USD/EGP rate. Nothing here is random - it is recorded market data.
"""
from datetime import datetime, timedelta

import requests

from models import HistoricalPrice, GoldPrice, db
from services.gold import KARATS, OUNCE_GRAMS, gold_service

YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F"
HEADERS = {"User-Agent": "Mozilla/5.0 (GoldTrack history backfill)"}


def _series(range_: str, interval: str):
    r = requests.get(YAHOO, params={"range": range_, "interval": interval}, headers=HEADERS, timeout=20)
    r.raise_for_status()
    result = r.json()["chart"]["result"][0]
    stamps = result.get("timestamp") or []
    closes = (result.get("indicators", {}).get("quote") or [{}])[0].get("close") or []
    out = []
    for ts, close in zip(stamps, closes):
        if close:
            out.append((datetime.utcfromtimestamp(ts), float(close)))
    return out


def backfill(days: int = 365, with_intraday: bool = True) -> dict:
    rate = gold_service.usd_egp()
    inserted_daily = 0

    # One read of what is already stored, then a single flush. A lookup per row
    # costs a network round trip each time and made this command time out on a
    # hosted database.
    stored = {(row.karat, row.date): row for row in HistoricalPrice.query.all()}
    series = _series("1y", "1d")
    print(f"history: {len(series)} daily closes from the provider", flush=True)

    for when, usd_oz in series:
        p24 = usd_oz / OUNCE_GRAMS * rate
        for karat in KARATS:
            price = round(p24 * karat / 24, 2)
            day = when.date()
            exists = stored.get((karat, day))
            if exists:
                exists.price_per_gram = price
            else:
                db.session.add(HistoricalPrice(karat=karat, price_per_gram=price, date=day, source="backfill"))
                inserted_daily += 1
    db.session.commit()
    print(f"history: {inserted_daily} new rows stored", flush=True)

    ticks = 0
    if with_intraday:
        try:
            for when, usd_oz in _series("1d", "15m"):
                if when < datetime.utcnow() - timedelta(hours=26):
                    continue
                p24 = usd_oz / OUNCE_GRAMS * rate
                for karat in KARATS:
                    db.session.add(GoldPrice(karat=karat, price_per_gram=round(p24 * karat / 24, 2),
                                             change=0, percentage_change=0, source="backfill",
                                             updated_at=when))
                    ticks += 1
            db.session.commit()
        except Exception:  # noqa: BLE001
            db.session.rollback()
        print(f"history: {ticks} intraday ticks stored", flush=True)

    return {"daily_rows": inserted_daily, "ticks": ticks, "egp_rate": rate}
