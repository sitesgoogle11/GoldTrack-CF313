from datetime import datetime

from . import db


class Alert(db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True, nullable=False)
    karat = db.Column(db.Integer, nullable=False)
    target_price = db.Column(db.Float, nullable=False)
    condition = db.Column(db.String(10), nullable=False)  # above | below
    status = db.Column(db.String(12), default="active", nullable=False)  # active | triggered | disabled
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    triggered_at = db.Column(db.DateTime)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "karat": self.karat,
            "target": self.target_price,
            "condition": self.condition,
            "status": self.status,
            "created_at": self.created_at.isoformat() + "Z",
            "triggered_at": self.triggered_at.isoformat() + "Z" if self.triggered_at else None,
        }
