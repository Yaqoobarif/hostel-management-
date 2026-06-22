from datetime import datetime, date, time
from decimal import Decimal
from zoneinfo import ZoneInfo
from flask import Blueprint, render_template, jsonify
from flask_login import login_required
from sqlalchemy import func, extract
from ..extensions import db
from ..models import Student, Payment

main_bp = Blueprint("main", __name__)
KABUL = ZoneInfo("Asia/Kabul")

def now_kabul():
    return datetime.now(KABUL)

@main_bp.get("/")
@login_required
def dashboard():
    now = now_kabul()
    today_start = datetime.combine(now.date(), time.min, tzinfo=KABUL)
    month_start = datetime(now.year, now.month, 1, tzinfo=KABUL)
    year_start = datetime(now.year, 1, 1, tzinfo=KABUL)

    def total_since(start):
        return db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.paid_at >= start).scalar() or Decimal("0")

    return render_template("dashboard.html",
        today_total=total_since(today_start),
        month_total=total_since(month_start),
        year_total=total_since(year_start),
        student_count=Student.query.count(),
        recent_payments=Payment.query.order_by(Payment.paid_at.desc()).limit(8).all(),
    )

@main_bp.get("/api/revenue-chart")
@login_required
def revenue_chart():
    now = now_kabul()
    # Current month daily amounts
    rows = db.session.query(
        func.date(Payment.paid_at).label("day"),
        func.coalesce(func.sum(Payment.amount), 0).label("total"),
    ).filter(
        extract("year", Payment.paid_at) == now.year,
        extract("month", Payment.paid_at) == now.month,
    ).group_by(func.date(Payment.paid_at)).order_by(func.date(Payment.paid_at)).all()
    return jsonify({
        "labels": [str(r.day) for r in rows],
        "values": [float(r.total) for r in rows],
    })
