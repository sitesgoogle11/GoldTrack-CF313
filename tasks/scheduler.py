"""Background price updates: every UPDATE_MINUTES, in-process APScheduler."""
import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler

log = logging.getLogger(__name__)


def start_scheduler(app):
    if app.config.get("DISABLE_SCHEDULER"):
        return None

    scheduler = BackgroundScheduler(daemon=True, timezone="Africa/Cairo")

    def tick():
        from services.gold import gold_service
        with app.app_context():
            try:
                ok = gold_service.refresh()
                log.info("scheduled price refresh: %s", "ok" if ok else "failed")
            except Exception:  # noqa: BLE001 - a scheduler job must never die
                log.exception("scheduled refresh crashed")

    scheduler.add_job(
        tick,
        "interval",
        minutes=int(app.config.get("UPDATE_MINUTES", 5)),
        id="gold-price-refresh",
        next_run_time=datetime.now() + timedelta(seconds=10),
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    scheduler.start()
    app.extensions["goldtrack_scheduler"] = scheduler
    return scheduler
