"""Auth helpers: JSON-aware guards and the admin gate."""
from functools import wraps

from flask import jsonify, redirect, request, url_for
from flask_login import current_user


def api_login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify(error="Please log in."), 401
        return view(*args, **kwargs)
    return wrapper


def api_admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify(error="Please log in."), 401
        if not current_user.is_admin:
            return jsonify(error="Admins only."), 403
        return view(*args, **kwargs)
    return wrapper


def page_admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login", next=request.path))
        if not current_user.is_admin:
            return redirect(url_for("pages.dashboard"))
        return view(*args, **kwargs)
    return wrapper
