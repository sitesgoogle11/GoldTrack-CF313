"""Register, log in, log out, forgot / reset password, profile."""
import os
from datetime import datetime
from urllib.parse import urlparse

from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.utils import secure_filename

from extensions import login_manager
from models import User, db
from services.portfolio import summarise
from utils.validation import ValidationError, clean_email

auth_bp = Blueprint("auth", __name__)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="password-reset")


def _safe_next(target):
    if not target:
        return None
    parsed = urlparse(target)
    return target if not parsed.netloc and target.startswith("/") else None


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))
    if request.method == "POST":
        try:
            name = (request.form.get("name") or "").strip()
            email = clean_email(request.form.get("email"))
            password = request.form.get("password") or ""
            if len(name) < 2:
                raise ValidationError("Enter your name.")
            if len(password) < 8:
                raise ValidationError("Password must be at least 8 characters.")
            if User.query.filter_by(email=email).first():
                raise ValidationError("That email is already registered. Try logging in.")
            user = User(name=name[:80], email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome to GoldTrack. Your account is ready.", "success")
            return redirect(url_for("pages.dashboard"))
        except ValidationError as exc:
            flash(str(exc), "error")
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("pages.dashboard"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Wrong email or password.", "error")
        elif not user.is_active_user:
            flash("This account is disabled. Contact the administrator.", "error")
        else:
            login_user(user, remember=bool(request.form.get("remember")))
            flash(f"Welcome back, {user.name.split()[0]}.", "success")
            return redirect(_safe_next(request.args.get("next")) or url_for("pages.dashboard"))
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("pages.index"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    link = None
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = _serializer().dumps(user.id)
            link = url_for("auth.reset_password", token=token, _external=True)
            current_app.logger.info("password reset link for %s: %s", email, link)
        flash("If that email is registered, a reset link has been created.", "info")
    return render_template("auth/forgot.html", link=link)


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    try:
        user_id = _serializer().loads(token, max_age=3600)
    except SignatureExpired:
        flash("That reset link has expired. Request a new one.", "error")
        return redirect(url_for("auth.forgot_password"))
    except BadSignature:
        flash("That reset link is not valid.", "error")
        return redirect(url_for("auth.forgot_password"))
    user = db.session.get(User, user_id)
    if not user:
        flash("That account no longer exists.", "error")
        return redirect(url_for("auth.forgot_password"))
    if request.method == "POST":
        password = request.form.get("password") or ""
        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
        else:
            user.set_password(password)
            db.session.commit()
            flash("Password updated. You can log in now.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/reset.html", token=token)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        if len(name) >= 2:
            current_user.name = name[:80]
        file = request.files.get("avatar")
        if file and file.filename:
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext in current_app.config["ALLOWED_AVATAR_EXT"]:
                os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
                fname = f"avatar_{current_user.id}_{secure_filename(file.filename)}"
                file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], fname))
                current_user.avatar = f"uploads/{fname}"
            else:
                flash("Profile picture must be a PNG, JPG or WEBP image.", "error")
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))
    return render_template("profile.html", summary=summarise(current_user), now=datetime.utcnow())
