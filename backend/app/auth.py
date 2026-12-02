from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
)

from .errors import ApiError
from .extensions import db, limiter
from .models import User
from .schemas import LoginIn, RegisterIn

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def current_user() -> User:
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        raise ApiError("Account not found.", 401)
    return user


def _session_response(user: User, status: int = 200):
    response = jsonify(user=user.to_dict())
    set_access_cookies(response, create_access_token(identity=str(user.id)))
    set_refresh_cookies(response, create_refresh_token(identity=str(user.id)))
    return response, status


@bp.post("/register")
@limiter.limit("10 per minute")
def register():
    data = RegisterIn.model_validate(request.get_json(silent=True) or {})
    email = data.email.lower()
    if db.session.scalar(db.select(User).filter_by(email=email)):
        raise ApiError("An account with this email already exists.", 409)
    user = User(email=email, name=data.name.strip())
    user.set_password(data.password)
    db.session.add(user)
    db.session.commit()
    return _session_response(user, 201)


@bp.post("/login")
@limiter.limit("10 per minute")
def login():
    data = LoginIn.model_validate(request.get_json(silent=True) or {})
    user = db.session.scalar(db.select(User).filter_by(email=data.email.lower()))
    if user is None or not user.check_password(data.password):
        raise ApiError("Invalid email or password.", 401)  # no user enumeration
    return _session_response(user)


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    user = current_user()
    response = jsonify(user=user.to_dict())
    set_access_cookies(response, create_access_token(identity=str(user.id)))
    return response


@bp.post("/logout")
def logout():
    response = jsonify(ok=True)
    unset_jwt_cookies(response)
    return response


@bp.get("/me")
@jwt_required()
def me():
    return jsonify(user=current_user().to_dict())
