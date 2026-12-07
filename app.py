"""GoldTrack - application factory, error handling and CLI commands.

Run locally:  python app.py
Production:   gunicorn "app:create_app()"
"""
import logging
import os

from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

from config import Config
from extensions import login_manager
from models import db
from routes import register_blueprints
from api import register_api
from services.gold import gold_service
from tasks.scheduler import start_scheduler


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # A serverless host serves the code from a read-only directory, so these
    # may not be creatable there. Nothing needs them when the database and the
    # upload folder are configured (which they are in production).
    for path in (app.instance_path, app.config["UPLOAD_FOLDER"]):
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            logging.getLogger(__name__).warning("cannot create %s on this host", path)

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    db.init_app(app)
    login_manager.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
         supports_credentials=True)

    register_blueprints(app)
    register_api(app)

    # ---------- error handling ----------
    def wants_json():
        return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"

    @app.errorhandler(400)
    def bad_request(error):
        if wants_json():
            return jsonify(error="That request could not be processed."), 400
        return render_template("errors/404.html", code=400, message="That request could not be processed."), 400

    @app.errorhandler(404)
    def not_found(error):
        if wants_json():
            return jsonify(error="Not found."), 404
        return render_template("errors/404.html", code=404, message="We could not find that page."), 404

    @app.errorhandler(413)
    def too_large(error):
        if wants_json():
            return jsonify(error="That file is too large."), 413
        return render_template("errors/404.html", code=413, message="That file is too large."), 413

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("unhandled error: %s", error)
        if wants_json():
            return jsonify(error="Something went wrong on our side. Please try again."), 500
        return render_template("errors/404.html", code=500,
                               message="Something went wrong on our side. Please try again."), 500

    # ---------- database + first price ----------
    with app.app_context():
        db.create_all()
        if gold_service.latest(21) is None:
            gold_service.refresh()

    # ---------- keep prices current ----------
    @app.before_request
    def _refresh_stale_prices():
        """A price read refreshes a stale feed.

        The scheduler below only runs on a host that keeps the process alive.
        On serverless hosting every request gets a fresh process, so the feed is
        refreshed on demand instead, at most once per LAZY_REFRESH_SECONDS.
        """
        if request.method in ("GET", "HEAD") and not request.path.startswith("/static"):
            gold_service.ensure_fresh()

    # ---------- background scheduler ----------
    start_scheduler(app)

    # ---------- CLI ----------
    @app.cli.command("create-admin")
    def create_admin():
        """Create (or promote) an admin account: flask --app app create-admin"""
        import click
        email = click.prompt("Admin email").strip().lower()
        password = click.prompt("Password", hide_input=True, confirmation_prompt=True)
        from models import User
        user = User.query.filter_by(email=email).first()
        if user:
            user.is_admin = True
            user.set_password(password)
            click.echo(f"Promoted existing account {email} to admin.")
        else:
            user = User(name="Admin", email=email, is_admin=True)
            user.set_password(password)
            db.session.add(user)
            click.echo(f"Created admin {email}.")
        db.session.commit()

    @app.cli.command("seed-history")
    def seed_history():
        """Backfill real daily gold history (1 year) and today's intraday ticks."""
        from tasks.backfill import backfill
        result = backfill()
        click_echo = f"backfilled {result['daily_rows']} daily rows, {result['ticks']} ticks"
        print(click_echo)

    @app.cli.command("refresh-prices")
    def refresh_prices():
        """Fetch prices once, without waiting for the scheduler."""
        ok = gold_service.refresh()
        print("refresh ok" if ok else f"refresh failed: {gold_service.state['last_error']}")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False, use_reloader=False)
