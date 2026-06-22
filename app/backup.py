import csv, json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from .extensions import db
from .models import Student, Payment, User

def create_backup(app):
    backup_dir = Path(app.config["BACKUP_DIR"])
    backup_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(ZoneInfo(app.config["TIMEZONE"]))
    payload = {
        "created_at": now.isoformat(),
        "timezone": app.config["TIMEZONE"],
        "students": [{
            "registration_number": s.registration_number, "name": s.first_name,
            "father_name": s.father_name, "room_number": s.room_number,
            "entry_date": s.dormitory_entry_date.isoformat(), "status": s.status
        } for s in Student.query.all()],
        "payments": [{
            "receipt_number": p.receipt_number, "student_registration": p.student.registration_number,
            "amount": str(p.amount), "fee_type": p.fee_type, "paid_at": p.paid_at.isoformat(),
            "payment_method": p.payment_method, "notes": p.notes,
            "created_by": p.created_by_user.email
        } for p in Payment.query.all()],
        "users": [{"name": u.name, "email": u.email, "role": u.role, "active": u.is_active} for u in User.query.all()],
    }
    filename = backup_dir / f"backup_{now.strftime('%Y%m%d_%H%M%S')}.json"
    filename.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    cutoff = now - timedelta(days=app.config["BACKUP_RETENTION_DAYS"])
    for old in backup_dir.glob("backup_*.json"):
        if datetime.fromtimestamp(old.stat().st_mtime, tz=ZoneInfo(app.config["TIMEZONE"])) < cutoff:
            old.unlink(missing_ok=True)
    return filename
