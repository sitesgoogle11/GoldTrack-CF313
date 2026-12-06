"""JSON auth + profile endpoints (the HTML pages use routes/auth.py)."""
import os

from flask import Blueprint, current_app, jsonify, request
from flask_login import current_user, login_user, logout_user
from werkzeug.utils import secure_filename

from models import User, db
from utils.security import api_login_required
from utils.validation import ValidationError, clean_email

auth_api = Blueprint("auth_api", __name__, url_prefix="/api/auth")


@auth_api.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        name = (data.get("name") or "").strip()
        email = clean_email(data.get("email"))
        password = data.get("password") or ""
        if len(name) < 2:
            raise ValidationError("Enter your name.")
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters.")
        if User.query.filter_by(email=email).first():
            raise ValidationError("That email is already registered.")
    except ValidationError as exc:
        return jsonify(error=str(exc)), 400
    user = User(name=name[:80], email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    login_user(user)
    return jsonify(user.to_dict()), 201


@auth_api.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = User.query.filter_by(email=(data.get("email") or "").lower()).first()
    if not user or not user.check_password(data.get("password") or ""):
        return jsonify(error="Wrong email or password."), 401
    if not user.is_active_user:
        return jsonify(error="This account is disabled."), 403
    login_user(user)
    return jsonify(user.to_dict())


@auth_api.post("/logout")
def logout():
    logout_user()
    return jsonify(ok=True)


@auth_api.get("/me")
def me():
    if not current_user.is_authenticated:
        return jsonify(user=None)
    return jsonify(user=current_user.to_dict())


@auth_api.patch("/profile")
@api_login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if len(name) >= 2:
        current_user.name = name[:80]
    db.session.commit()
    return jsonify(user=current_user.to_dict())
