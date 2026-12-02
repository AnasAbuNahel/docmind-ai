import logging

from flask import Flask, jsonify
from flask_cors import CORS

from .config import Config
from .errors import register_error_handlers
from .extensions import db, jwt, limiter


def create_app(config: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config)
    _check_secrets(app)
    logging.basicConfig(level=logging.INFO)

    db.init_app(app)
    jwt.init_app(app)
    limiter.init_app(app)
    if app.config["CORS_ORIGINS"]:
        CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    from . import auth, chat, documents

    app.register_blueprint(auth.bp)
    app.register_blueprint(documents.bp)
    app.register_blueprint(chat.bp)
    register_error_handlers(app)
    _register_jwt_handlers()

    @app.get("/api/health")
    def health():
        return jsonify(
            status="ok",
            ai="claude" if app.config["ANTHROPIC_API_KEY"] else "demo",
            semantic_search=bool(app.config["VOYAGE_API_KEY"]),
        )

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        if not app.debug and not app.testing:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    with app.app_context():
        db.create_all()
    return app


def _check_secrets(app: Flask) -> None:
    if app.debug or app.testing:
        app.config["SECRET_KEY"] = app.config["SECRET_KEY"] or "dev-secret"
        app.config["JWT_SECRET_KEY"] = (
            app.config["JWT_SECRET_KEY"] or "dev-jwt-secret-change-me-in-production-please"
        )
        return
    if len(app.config["JWT_SECRET_KEY"]) < 32 or not app.config["SECRET_KEY"]:
        raise RuntimeError("Set SECRET_KEY and a JWT_SECRET_KEY of at least 32 characters.")


def _register_jwt_handlers() -> None:
    @jwt.unauthorized_loader
    def _missing(reason):
        return jsonify(error="Please sign in."), 401

    @jwt.invalid_token_loader
    def _invalid(reason):
        return jsonify(error="Session invalid. Please sign in again."), 401

    @jwt.expired_token_loader
    def _expired(_header, _payload):
        return jsonify(error="Session expired."), 401
