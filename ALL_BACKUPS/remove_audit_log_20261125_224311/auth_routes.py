"""Authentication routes: /setup, /login, /logout, login_required decorator."""
from __future__ import annotations

from functools import wraps

from flask import (
    Blueprint, abort, flash, redirect, render_template, request, session, url_for,
)

from app import auth

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("authenticated"):
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)
    return wrapped


def _safe_next() -> str:
    target = request.args.get("next", "") or request.form.get("next", "")
    # Only allow local absolute paths (no protocol-relative / external redirects).
    if target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("main.index")


@auth_bp.route("/setup", methods=["GET", "POST"])
def setup():
    auth.ensure_seeded()
    if auth.is_configured():
        return redirect(url_for("auth.login"))
    error = None
    if request.method == "POST":
        user = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if not user or not password:
            error = "Username and password are required."
        elif password != confirm:
            error = "Passwords do not match."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        else:
            auth.set_password(user, password)
            session["authenticated"] = True
            session["user"] = user
            flash("Investigator account created. Welcome.", "success")
            return redirect(url_for("main.index"))
    return render_template("setup.html", error=error)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    auth.ensure_seeded()
    if not auth.is_configured():
        return redirect(url_for("auth.setup"))
    if session.get("authenticated"):
        return redirect(url_for("main.index"))
    error = None
    if request.method == "POST":
        user = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if auth.verify(user, password):
            session["authenticated"] = True
            session["user"] = user
            from app.core import audit
            audit.log(user, "login", request.remote_addr or "")
            flash(f"Signed in as {user}.", "success")
            return redirect(_safe_next())
        error = "Invalid username or password."
    return render_template("login.html", error=error, next_target=request.args.get("next", ""))


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("Signed out.", "info")
    return redirect(url_for("auth.login"))
