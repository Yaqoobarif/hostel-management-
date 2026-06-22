import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from flask import Flask
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import text

from .extensions import db
from .models import User
from .backup import create_backup

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "لطفاً ابتدا وارد سیستم شوید."
login_manager.login_message_category = "warning"
csrf = CSRFProtect()
scheduler = BackgroundScheduler(timezone=ZoneInfo("Asia/Kabul"))

def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "unsafe-development-key-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///dormitory.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=16 * 1024 * 1024,
        TIMEZONE="Asia/Kabul",
        ENABLE_BACKUPS=os.getenv("ENABLE_BACKUPS", "true").lower() == "true",
        BACKUP_HOUR=int(os.getenv("BACKUP_HOUR", "2")),
        BACKUP_RETENTION_DAYS=int(os.getenv("BACKUP_RETENTION_DAYS", "30")),
        BACKUP_DIR=str(Path(app.root_path).parent / "backups"),
    )
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["BACKUP_DIR"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .routes.auth import auth_bp
    from .routes.main import main_bp
    from .routes.students import students_bp
    from .routes.payments import payments_bp
    from .routes.reports import reports_bp
    from .routes.admin import admin_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(students_bp, url_prefix="/students")
    app.register_blueprint(payments_bp, url_prefix="/payments")
    app.register_blueprint(reports_bp, url_prefix="/reports")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.template_filter("af_datetime")
    def af_datetime(value, fmt="%Y-%m-%d %H:%M"):
        if not value:
            return ""
        af = ZoneInfo(app.config["TIMEZONE"])
        if value.tzinfo is None:
            value = value.replace(tzinfo=af)
        return value.astimezone(af).strftime(fmt)

    @app.context_processor
    def globals_context():
        return {"app_timezone": app.config["TIMEZONE"]}

    @app.get("/health")
    def health():
        try:
            db.session.execute(text("SELECT 1"))
            return {"status": "ok", "time": datetime.now(ZoneInfo("Asia/Kabul")).isoformat()}
        except Exception:
            return {"status": "database-unavailable"}, 503

    with app.app_context():
        db.create_all()
        _bootstrap_admin()
        _start_scheduler(app)

    @app.cli.command("init-db")
    def init_db_command():
        db.create_all()
        _bootstrap_admin()
        print("Database initialized.")

    return app

def _bootstrap_admin():
    if User.query.count() != 0:
        return
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL")
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
    if not email or not password:
        return
    user = User(name="System Administrator", email=email.lower().strip(), role="admin", is_active=True)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

def _start_scheduler(app):
    if not app.config["ENABLE_BACKUPS"] or scheduler.running:
        return
    def scheduled_backup():
        with app.app_context():
            create_backup(app)
    scheduler.add_job(
        scheduled_backup,
        "cron",
        hour=app.config["BACKUP_HOUR"],
        minute=0,
        id="daily_database_backup",
        replace_existing=True,
    )
    scheduler.start()
