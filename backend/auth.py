"""JWT authentication, session versioning, RBAC decorators, and audit helpers."""

from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import current_app, g, jsonify, request
from extensions import db
from models import AuditLog, User


def create_access_token(user: User) -> str:
    """Generate a signed JWT token bound to user's current session_version."""
    now = datetime.now(timezone.utc)
    expires_hours = current_app.config.get("JWT_EXPIRES_HOURS", 12)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "sv": user.session_version or 1,
        "iat": now,
        "exp": now + timedelta(hours=expires_hours),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def decode_token(token: str) -> dict:
    """Decode and verify a JWT token."""
    return jwt.decode(token, current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])


def _extract_bearer_token():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    return auth_header.split(" ", 1)[1].strip()


def _validate_user_from_payload(payload: dict):
    user = db.session.get(User, int(payload["sub"]))
    if not user or not user.is_active:
        return None
    token_sv = payload.get("sv")
    if token_sv is not None and token_sv != (user.session_version or 1):
        return None
    return user


def load_optional_user():
    """Populate g.current_user if a valid Bearer token is present, otherwise None."""
    g.current_user = None
    token = _extract_bearer_token()
    if not token:
        return None
    try:
        payload = decode_token(token)
        g.current_user = _validate_user_from_payload(payload)
    except Exception:
        g.current_user = None
    return g.current_user


def login_required(fn):
    """Require a valid active JWT user for the endpoint."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication token is required."}), 401
        try:
            payload = decode_token(token)
            user = _validate_user_from_payload(payload)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Authentication token has expired."}), 401
        except Exception:
            return jsonify({"error": "Invalid authentication token."}), 401

        if not user:
            return jsonify({"error": "Session expired, invalidated, or user inactive."}), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles):
    """Enforce role-based access control on an endpoint."""

    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if g.current_user.role not in allowed_roles:
                return (
                    jsonify(
                        {
                            "error": "Forbidden: insufficient role permissions.",
                            "required_roles": list(allowed_roles),
                            "current_role": g.current_user.role,
                        }
                    ),
                    403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def record_audit(action: str, entity_type: str, entity_id=None, details: str = None, user_id=None):
    """Persist an audit log record in the current database session."""
    actor_id = user_id
    if actor_id is None and hasattr(g, "current_user") and g.current_user is not None:
        actor_id = g.current_user.id
    ip_address = request.remote_addr if request else None
    entry = AuditLog(
        user_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    db.session.add(entry)
    return entry
