"""Database layer: one module per domain area, one shared SQLAlchemy handle."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user import User                    # noqa: E402,F401
from .gold import GoldPrice, HistoricalPrice  # noqa: E402,F401
from .portfolio import Holding, Transaction   # noqa: E402,F401
from .alert import Alert                  # noqa: E402,F401
from .notification import Notification    # noqa: E402,F401
from .system import AdminLog              # noqa: E402,F401

__all__ = [
    "db", "User", "GoldPrice", "HistoricalPrice", "Holding",
    "Transaction", "Alert", "Notification", "AdminLog",
]
