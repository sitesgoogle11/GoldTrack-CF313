from datetime import datetime

from . import db


class GoldPrice(db.Model):
    """Append-only tick table. Every fetch is stored, so it doubles as the
    short-range price history the charts read from."""
    __tablename__ = "gold_prices"

    id = db.Column(db.Integer, primary_key=True)
    karat = db.Column(db.Integer, index=True, nullable=False)
    price_per_gram = db.Column(db.Float, nullable=False)
    change = db.Column(db.Float, default=0.0)
    percentage_change = db.Column(db.Float, default=0.0)
    source = db.Column(db.String(20), default="api")  # api | manual | backfill
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, index=True, nullable=False)

    __table_args__ = (db.Index("ix_gold_prices_karat_time", "karat", "updated_at"),)

    def to_dict(self) -> dict:
        return {
            "karat": self.karat,
            "price": round(self.price_per_gram, 2),
            "change": round(self.change or 0, 2),
            "percentage_change": round(self.percentage_change or 0, 2),
            "source": self.source,
            "updated_at": self.updated_at.isoformat() + "Z",
        }


class HistoricalPrice(db.Model):
    """One close per karat per day, used for the 1M / 6M / 1Y ranges."""
    __tablename__ = "historical_prices"

    id = db.Column(db.Integer, primary_key=True)
    karat = db.Column(db.Integer, index=True, nullable=False)
    price_per_gram = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, index=True, nullable=False)
    source = db.Column(db.String(20), default="backfill")

    __table_args__ = (db.UniqueConstraint("karat", "date", name="uq_hist_karat_date"),)
