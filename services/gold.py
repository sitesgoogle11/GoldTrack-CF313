"""The one place that talks to a gold price provider.

Everything else in the app - cards, calculators, portfolio valuation, charts,
alerts - reads the stored prices from this service, so a single successful
fetch updates the whole product.

Provider chain (first one that answers wins):
  1. GoldAPI.io   - needs GOLD_API_KEY, returns EGP gram prices directly
  2. gold-api.com - keyless XAU/USD spot, converted with a live USD/EGP rate
  3. last stored price - the app keeps working when the network does not
"""
import logging
import threading
from datetime import date, datetime, timedelta

import requests
from flask import current_app
from sqlalchemy import func

from models import HistoricalPrice, GoldPrice, db

log = logging.getLogger(__name__)

KARATS = (24, 21, 18)
OUNCE_GRAMS = 31.1035
GOLD_POUND_GRAMS = 8.0  # an Egyptian gold pound is 8 g of 21K

# A stored tick is served as-is while it is younger than this. Past it, the
# next price read fetches a new one - that is what keeps the feed current on a
# host with no background job.
LAZY_REFRESH_SECONDS = 300
# After a failed fetch, wait this long before trying again, so a provider
# outage does not turn every page view into a 12-second stall.
LAZY_FAIL_BACKOFF = 60
# One fetch at a time inside a process; a burst of visitors waits for the same
# fetch instead of each starting its own.
_refresh_lock = threading.Lock()


class GoldPriceService:
    def __init__(self):
        self._fx = {"rate": None, "at": None}
        self.state = {
            "ok": None,
            "provider": None,
            "last_ok": None,
            "last_error": None,
            "last_attempt": None,
        }

    # ------------------------------------------------------------------
    # providers
    # ------------------------------------------------------------------
    def usd_egp(self) -> float:
        """Live USD -> EGP rate, cached for FX_CACHE_SECONDS."""
        now = datetime.utcnow()
        ttl = current_app.config.get("FX_CACHE_SECONDS", 3600)
        if self._fx["rate"] and self._fx["at"] and (now - self._fx["at"]).total_seconds() < ttl:
            return self._fx["rate"]
        r = requests.get("https://open.er-api.com/v6/latest/USD", timeout=8)
        r.raise_for_status()
        rate = float(r.json()["rates"]["EGP"])
        self._fx = {"rate": rate, "at": now}
        return rate

    def _from_goldapi(self, key: str) -> dict:
        r = requests.get(
            "https://www.goldapi.io/api/XAU/EGP",
            headers={"x-access-token": key, "Content-Type": "application/json"},
            timeout=8,
        )
        r.raise_for_status()
        d = r.json()
        p24 = float(d["price_gram_24k"])
        return {
            "provider": "goldapi.io",
            "karats": {24: p24, 21: float(d.get("price_gram_21k") or p24 * 21 / 24),
                       18: float(d.get("price_gram_18k") or p24 * 18 / 24)},
            "ounce_usd": float(d.get("price") or 0) or None,
            "egp_rate": None,
        }

    def _from_gold_api(self) -> dict:
        r = requests.get("https://api.gold-api.com/price/XAU", timeout=8)
        r.raise_for_status()
        usd_oz = float(r.json()["price"])
        rate = self.usd_egp()
        p24 = usd_oz / OUNCE_GRAMS * rate
        return {
            "provider": "gold-api.com",
            "karats": {24: p24, 21: p24 * 21 / 24, 18: p24 * 18 / 24},
            "ounce_usd": usd_oz,
            "egp_rate": rate,
        }

    def fetch_provider(self) -> dict:
        """Try the configured provider, then the keyless one."""
        choice = current_app.config.get("GOLD_API_PROVIDER", "auto")
        key = current_app.config.get("GOLD_API_KEY", "")
        errors = []
        order = ["goldapi", "gold-api"] if (choice == "auto" and key) else [choice] if choice != "auto" else ["gold-api"]
        for name in order:
            try:
                if name == "goldapi" and key:
                    return self._from_goldapi(key)
                if name == "gold-api":
                    return self._from_gold_api()
            except Exception as exc:  # noqa: BLE001 - provider errors are expected
                errors.append(f"{name}: {exc}")
                log.warning("gold provider %s failed: %s", name, exc)
        raise RuntimeError("; ".join(errors) or "no provider configured")

    # ------------------------------------------------------------------
    # on-demand refresh (no background job needed)
    # ------------------------------------------------------------------
    def stored_age(self):
        """Seconds since the newest stored tick, or None when nothing is stored."""
        row = GoldPrice.query.order_by(GoldPrice.updated_at.desc(), GoldPrice.id.desc()).first()
        if row is None or row.updated_at is None:
            return None
        return (datetime.utcnow() - row.updated_at).total_seconds()

    def ensure_fresh(self, max_age=None) -> bool:
        """Refresh only when what is stored is older than the cache window.

        Serverless hosts stop the process between requests, so the scheduler
        never runs there and nothing else would ever fetch a new price. Every
        price read calls this instead: the first reader after the window pays
        for one fetch, everyone else reads the stored tick.
        """
        if not current_app.config.get("LAZY_REFRESH", True):
            return False
        window = int(max_age if max_age is not None else
                     current_app.config.get("LAZY_REFRESH_SECONDS", LAZY_REFRESH_SECONDS))
        age = self.stored_age()
        if age is not None and age < window:
            return False
        last_attempt = self.state.get("last_attempt")
        if self.state.get("ok") is False and last_attempt is not None:
            if (datetime.utcnow() - last_attempt).total_seconds() < min(window, LAZY_FAIL_BACKOFF):
                return False  # the feed failed a moment ago; serve what we have
        if not _refresh_lock.acquire(blocking=False):
            return False  # another request is already fetching
        try:
            # the lock is process-wide, so re-check: the fetch we waited for
            # may have just landed
            age = self.stored_age()
            if age is not None and age < window:
                return False
            log.info("lazy price refresh: stored tick is %.0fs old", age or -1)
            return self.refresh()
        finally:
            _refresh_lock.release()

    # ------------------------------------------------------------------
    # writes
    # ------------------------------------------------------------------
    def _previous(self, karat: int):
        return (
            GoldPrice.query.filter_by(karat=karat)
            .order_by(GoldPrice.updated_at.desc(), GoldPrice.id.desc())
            .first()
        )

    def save_prices(self, karats: dict, source: str = "api", provider: str | None = None) -> dict:
        """Store one tick per karat and compute change vs the previous tick."""
        saved = {}
        for karat, price in karats.items():
            prev = self._previous(karat)
            change = round(price - prev.price_per_gram, 2) if prev else 0.0
            pct = round(change / prev.price_per_gram * 100, 3) if prev and prev.price_per_gram else 0.0
            row = GoldPrice(karat=karat, price_per_gram=round(price, 2), change=change,
                            percentage_change=pct, source=source, updated_at=datetime.utcnow())
            db.session.add(row)
            saved[karat] = row
        db.session.commit()

        # keep the daily close table fed for the long ranges
        today = date.today()
        for karat, row in saved.items():
            existing = HistoricalPrice.query.filter_by(karat=karat, date=today).first()
            if existing:
                existing.price_per_gram = row.price_per_gram
                existing.source = source
            else:
                db.session.add(HistoricalPrice(karat=karat, price_per_gram=row.price_per_gram,
                                               date=today, source=source))
        db.session.commit()

        self.state.update(ok=True, provider=provider or source,
                          last_ok=datetime.utcnow(), last_error=None, last_attempt=datetime.utcnow())
        return saved

    def refresh(self) -> bool:
        """Fetch, store, then run alert + portfolio checks."""
        from services.alerts import run_checks  # local import avoids a cycle

        self.state["last_attempt"] = datetime.utcnow()
        try:
            data = self.fetch_provider()
            self.save_prices(data["karats"], source="api", provider=data["provider"])
        except Exception as exc:  # noqa: BLE001 - never crash the app on a feed error
            self.state.update(ok=False, last_error=str(exc)[:250], last_attempt=datetime.utcnow())
            log.warning("gold refresh failed: %s", exc)
            return False
        try:
            run_checks(self.current_prices())
        except Exception:  # noqa: BLE001
            log.exception("alert/notification checks failed")
        return True

    # ------------------------------------------------------------------
    # reads
    # ------------------------------------------------------------------
    def latest(self, karat: int):
        return (
            GoldPrice.query.filter_by(karat=karat)
            .order_by(GoldPrice.updated_at.desc(), GoldPrice.id.desc())
            .first()
        )

    def price_of(self, karat: int):
        row = self.latest(karat)
        return row.price_per_gram if row else None

    def current_prices(self) -> dict:
        rows = {k: self.latest(k) for k in KARATS}
        out = {"karats": {}, "api_ok": bool(self.state["ok"]) if self.state["ok"] is not None else True,
               "provider": self.state["provider"] or self._last_source(), "last_error": self.state["last_error"],
               "last_ok": self.state["last_ok"].isoformat() + "Z" if self.state["last_ok"] else None,
               "egp_rate": self._fx["rate"]}
        for karat, row in rows.items():
            if row is None:
                out["karats"][karat] = {"karat": karat, "price": None, "change": 0, "percentage_change": 0,
                                        "updated_at": None, "source": None}
                continue
            out["karats"][karat] = row.to_dict()
        # the cards show the day's move, measured against yesterday's close
        for karat in KARATS:
            if out["karats"][karat]["price"] is not None:
                day = self.daily_change(karat)
                out["karats"][karat]["change"] = day["change"]
                out["karats"][karat]["percentage_change"] = day["pct"]

        p24 = out["karats"].get(24, {}).get("price")
        p21 = out["karats"].get(21, {}).get("price")
        out["gold_pound"] = round(p21 * GOLD_POUND_GRAMS, 2) if p21 else None
        out["ounce_egp"] = round(p24 * OUNCE_GRAMS, 2) if p24 else None
        out["ounce_usd"] = round(p24 * OUNCE_GRAMS / self._fx["rate"], 2) if p24 and self._fx["rate"] else None
        latest_ts = max((r.updated_at for r in rows.values() if r), default=None)
        out["updated_at"] = latest_ts.isoformat() + "Z" if latest_ts else None
        return out

    # ------------------------------------------------------------------
    # history & statistics
    # ------------------------------------------------------------------
    def history(self, karat: int, days: int) -> dict:
        """Real stored history: ticks for short ranges, daily closes for long."""
        days = max(1, min(int(days), 365))
        since = datetime.utcnow() - timedelta(days=days)
        points = []
        if days <= 1:
            rows = (
                GoldPrice.query.filter(GoldPrice.karat == karat, GoldPrice.updated_at >= since)
                .order_by(GoldPrice.updated_at.asc())
                .all()
            )
            points = [(r.updated_at, r.price_per_gram) for r in rows]
            if len(points) < 3:  # thin tick data -> fall back to daily closes
                rows = (
                    HistoricalPrice.query.filter(HistoricalPrice.karat == karat,
                                                 HistoricalPrice.date >= since.date())
                    .order_by(HistoricalPrice.date.asc()).all()
                )
                points = [(datetime.combine(r.date, datetime.min.time()), r.price_per_gram) for r in rows]
        else:
            rows = (
                HistoricalPrice.query.filter(HistoricalPrice.karat == karat,
                                             HistoricalPrice.date >= since.date())
                .order_by(HistoricalPrice.date.asc()).all()
            )
            points = [(datetime.combine(r.date, datetime.min.time()), r.price_per_gram) for r in rows]

        values = [round(v, 2) for _, v in points]
        labels = [t.strftime("%d %b %H:%M") if days <= 1 else t.strftime("%d %b") for t, _ in points]
        stats = self._stats(values)
        return {"karat": karat, "days": days, "labels": labels, "values": values, "stats": stats}

    @staticmethod
    def _stats(values):
        if not values:
            return None
        return {
            "current": values[-1],
            "high": max(values),
            "low": min(values),
            "avg": round(sum(values) / len(values), 2),
            "first": values[0],
            "change": round(values[-1] - values[0], 2),
            "change_pct": round((values[-1] - values[0]) / values[0] * 100, 2) if values[0] else 0,
        }

    def daily_change(self, karat: int) -> dict:
        today = date.today()
        rows = (
            HistoricalPrice.query.filter(HistoricalPrice.karat == karat,
                                         HistoricalPrice.date >= today - timedelta(days=7))
            .order_by(HistoricalPrice.date.asc()).all()
        )
        if len(rows) >= 2:
            first, last = rows[-2].price_per_gram, rows[-1].price_per_gram
            return {"change": round(last - first, 2),
                    "pct": round((last - first) / first * 100, 2) if first else 0}
        row = self.latest(karat)
        if row:
            return {"change": round(row.change or 0, 2), "pct": round(row.percentage_change or 0, 2)}
        return {"change": 0, "pct": 0}

    def _last_source(self):
        row = GoldPrice.query.order_by(GoldPrice.updated_at.desc(), GoldPrice.id.desc()).first()
        return {"api": "live feed", "manual": "manual entry", "backfill": "stored history"}.get(
            row.source if row else "", None)

    def status(self) -> dict:
        # The in-memory state only lives as long as the process, so on a
        # serverless host a fresh instance would otherwise report "not called
        # yet" next to real prices. Fall back to the last stored tick.
        last_row = (GoldPrice.query.order_by(GoldPrice.updated_at.desc(), GoldPrice.id.desc()).first())
        last_ok = self.state["last_ok"] or (last_row.updated_at if last_row else None)
        provider = self.state["provider"] or self._last_source()
        return {
            "ok": self.state["ok"] if self.state["ok"] is not None else bool(last_row),
            "provider": provider,
            "last_ok": last_ok.isoformat() + "Z" if last_ok else None,
            "last_error": self.state["last_error"],
            "last_attempt": self.state["last_attempt"].isoformat() + "Z" if self.state["last_attempt"] else None,
            "ticks": db.session.query(func.count(GoldPrice.id)).scalar(),
            "daily_closes": db.session.query(func.count(HistoricalPrice.id)).scalar(),
        }


gold_service = GoldPriceService()
