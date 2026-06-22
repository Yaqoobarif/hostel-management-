from functools import wraps
from flask import abort, request
from flask_login import current_user
from .extensions import db
from .models import AuditLog

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return abort(401)
        if not current_user.is_admin:
            return abort(403)
        return view(*args, **kwargs)
    return wrapped

def log_action(action, entity_type, entity_id=None, details=None):
    user_id = current_user.id if current_user.is_authenticated else None
    log = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
        ip_address=(request.headers.get("X-Forwarded-For", request.remote_addr) or "")[:64],
    )
    db.session.add(log)
