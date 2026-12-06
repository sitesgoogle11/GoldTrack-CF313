"""REST API: thin handlers, all logic in services/ and utils/."""
from .admin import admin_api
from .alerts import alerts_api
from .auth import auth_api
from .calc import calc_api
from .notifications import notifications_api
from .portfolio import portfolio_api
from .prices import prices_api

BLUEPRINTS = (prices_api, calc_api, portfolio_api, alerts_api,
              notifications_api, auth_api, admin_api)


def register_api(app):
    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
