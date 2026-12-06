"""HTML routes (server-rendered pages). JSON lives in the api/ package."""
from .admin import admin_bp
from .auth import auth_bp
from .pages import pages_bp

BLUEPRINTS = (pages_bp, auth_bp, admin_bp)


def register_blueprints(app):
    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
