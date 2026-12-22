# Browser History Forensics — Flask application factory
# Creates the Flask app instance and registers blueprints.

import os
import secrets
from flask import Flask


def create_app(config=None):
    # Flask(__name__) resolves root_path to the package directory ('app'),
    # but our templates live in 'app/templates/'. Point Flask to the real
    # template folder so it finds app/templates/ as the template folder.
    # Use the directory of this file's parent's parent to reach the
    # project root (where app/templates is located).
    file_dir = os.path.dirname(os.path.abspath(__file__))  # app/
    project_root = os.path.dirname(file_dir)               # /c/Users/amana/
    app = Flask(
        __name__,
        template_folder=os.path.join(project_root, "app", "templates"),
        static_folder=os.path.join(project_root, "app", "static"),
    )

    # ---- Config ----
    app.config["UPLOAD_FOLDER"] = "uploads"
    app.config["REPORT_FOLDER"] = "reports"
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload cap
    from app.auth import get_secret_key
    app.config["SECRET_KEY"] = get_secret_key()
    # Session cookie is HTTP-only + SameSite=Lax; secure only when HTTPS is used.
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # ---- Extensions ----
    # (Flask is the only required dependency; compress is optional.)
    # from flask_compress import Compress
    # Compress(app)

    # ---- Register blueprints ----
    from app.routes import main as main_blueprint
    from app.auth_routes import auth_bp
    app.register_blueprint(main_blueprint)
    app.register_blueprint(auth_bp)

    # ---- Authentication guard: every page except setup/login/static requires login ----
    from app.core import audit
    @app.before_request
    def _require_login():
        from flask import request, redirect, url_for, session, abort, flash
        endpoint = request.endpoint or ""
        if endpoint.startswith("auth.") or endpoint == "static":
            return None
        if not session.get("authenticated"):
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        if request.method == "POST":
            from app.core import multidevice
            if multidevice.role_of(session.get("user", "")) == "viewer":
                flash("Your role is read-only (viewer).", "error")
                return redirect(request.referrer or url_for("main.index"))
            from app.core import csrf
            if not endpoint.startswith("auth.") and not csrf.valid(
                    session, request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")):
                audit.log(session.get("user", ""), "csrf_rejected", request.path)
                abort(403, description="CSRF token missing or invalid")
        return None

    @app.context_processor
    def inject_csrf():
        from flask import session
        from app.core import csrf
        return {"csrf_token": csrf.ensure_token(session)}

    # ---- Root route is owned by the blueprint (main.index) ----
    # Previously a second @app.route("/") home() was registered here, colliding
    # with main.index. The template home.html is retained as a static welcome
    # page at /welcome so existing content is preserved without ambiguity.
    @app.route("/welcome")
    def home():
        from flask import render_template
        return render_template("home.html", title="Home Forensics")

    return app
