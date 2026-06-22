from pathlib import Path
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_from_directory
from flask_login import login_required, current_user
from ..extensions import db
from ..models import User, AuditLog
from ..security import admin_required, log_action
from ..backup import create_backup

admin_bp = Blueprint("admin", __name__)

@admin_bp.get("/users")
@login_required
@admin_required
def users():
    return render_template("admin_users.html", users=User.query.order_by(User.created_at.desc()).all())

@admin_bp.post("/users/<int:user_id>/role")
@login_required
@admin_required
def update_role(user_id):
    user = db.get_or_404(User, user_id)
    role = request.form.get("role")
    if role not in ("admin", "accountant"):
        flash("نقش نامعتبر است.", "danger")
    elif user.id == current_user.id:
        flash("نمی‌توانید نقش خود را از این صفحه تغییر دهید.", "warning")
    else:
        user.role = role
        log_action("UPDATE_ROLE", "user", user.id, f"Role changed to {role}")
        db.session.commit()
        flash("نقش کاربر تغییر کرد.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.post("/users/<int:user_id>/toggle")
@login_required
@admin_required
def toggle_user(user_id):
    user = db.get_or_404(User, user_id)
    if user.id == current_user.id:
        flash("نمی‌توانید حساب خود را غیرفعال کنید.", "warning")
    else:
        user.is_active = not user.is_active
        log_action("TOGGLE_ACTIVE", "user", user.id, f"Active={user.is_active}")
        db.session.commit()
        flash("وضعیت کاربر تغییر کرد.", "success")
    return redirect(url_for("admin.users"))

@admin_bp.get("/audit-logs")
@login_required
@admin_required
def audit_logs():
    return render_template("audit_logs.html", logs=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(500).all())

@admin_bp.post("/backup")
@login_required
@admin_required
def manual_backup():
    path = create_backup(current_app)
    log_action("BACKUP", "system", None, f"Manual backup: {path.name}")
    db.session.commit()
    flash("پشتیبان‌گیری با موفقیت ساخته شد.", "success")
    return redirect(url_for("admin.audit_logs"))

@admin_bp.get("/backups/<path:filename>")
@login_required
@admin_required
def download_backup(filename):
    return send_from_directory(current_app.config["BACKUP_DIR"], filename, as_attachment=True)
