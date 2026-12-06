from datetime import datetime

from . import db


class Holding(db.Model):
    """A gold item the user owns: karat, weight, what they paid per gram."""
    __tablename__ = "portfolio"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True, nullable=False)
    karat = db.Column(db.Integer, nullable=False)
    weight = db.Column(db.Float, nullable=False)          # grams
    purchase_price = db.Column(db.Float, nullable=False)  # EGP per gram
    purchase_date = db.Column(db.Date)
    fees = db.Column(db.Float, default=0.0)
    note = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self, price_per_gram=None) -> dict:
        value = round(self.weight * price_per_gram, 2) if price_per_gram else None
        invested = round(self.weight * self.purchase_price + (self.fees or 0), 2)
        return {
            "id": self.id,
            "karat": self.karat,
            "weight": self.weight,
            "purchase_price": self.purchase_price,
            "purchase_date": self.purchase_date.isoformat() if self.purchase_date else None,
            "fees": self.fees or 0,
            "note": self.note,
            "value": value,
            "investment": invested,
            "profit": round(value - invested, 2) if value is not None else None,
        }


class Transaction(db.Model):
    """Audit trail of portfolio changes (buy / sell / edit / delete)."""
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True, nullable=False)
    kind = db.Column(db.String(20), nullable=False)
    karat = db.Column(db.Integer)
    weight = db.Column(db.Float)
    price_per_gram = db.Column(db.Float)
    total = db.Column(db.Float)
    note = db.Column(db.String(160))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
