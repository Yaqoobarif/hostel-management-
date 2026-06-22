from datetime import datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import or_
from ..extensions import db
from ..models import Payment, Student
from ..security import log_action

payments_bp = Blueprint("payments", __name__)
KABUL = ZoneInfo("Asia/Kabul")

def parse_payment(form):
    try:
        amount = Decimal(form.get("amount", "0"))
        if amount <= 0:
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("مقدار فیس باید بیشتر از صفر باشد.")
    try:
        raw = form.get("paid_at", "")
        paid_at = datetime.strptime(raw, "%Y-%m-%dT%H:%M").replace(tzinfo=KABUL)
    except ValueError:
        raise ValueError("تاریخ و ساعت پرداخت معتبر نیست.")
    return {
        "receipt_number": form.get("receipt_number", "").strip(),
        "student_id": int(form.get("student_id", "0")),
        "amount": amount,
        "fee_type": form.get("fee_type", "").strip(),
        "paid_at": paid_at,
        "payment_method": form.get("payment_method", "").strip(),
        "notes": form.get("notes", "").strip() or None,
    }

@payments_bp.get("/")
@login_required
def list_payments():
    q = request.args.get("q", "").strip()
    fee_type = request.args.get("fee_type", "").strip()
    method = request.args.get("method", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    query = Payment.query.join(Student)
    if q:
        p = f"%{q}%"
        query = query.filter(or_(Payment.receipt_number.ilike(p), Student.first_name.ilike(p), Student.registration_number.ilike(p)))
    if fee_type: query = query.filter(Payment.fee_type == fee_type)
    if method: query = query.filter(Payment.payment_method == method)
    if date_from:
        query = query.filter(Payment.paid_at >= datetime.strptime(date_from, "%Y-%m-%d").replace(tzinfo=KABUL))
    if date_to:
        query = query.filter(Payment.paid_at < datetime.strptime(date_to, "%Y-%m-%d").replace(tzinfo=KABUL).replace(hour=23, minute=59, second=59))
    payments = query.order_by(Payment.paid_at.desc()).all()
    return render_template("payments.html", payments=payments, students=Student.query.order_by(Student.first_name).all(), filters=request.args)

@payments_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_payment():
    students = Student.query.filter_by(status="active").order_by(Student.first_name).all()
    if request.method == "POST":
        try:
            data = parse_payment(request.form)
            if not data["receipt_number"] or not data["fee_type"] or not data["payment_method"]:
                raise ValueError("فیلدهای ضروری را تکمیل کنید.")
            if not db.session.get(Student, data["student_id"]):
                raise ValueError("محصل انتخاب‌شده وجود ندارد.")
            if Payment.query.filter_by(receipt_number=data["receipt_number"]).first():
                raise ValueError("شماره رسید تکراری است.")
            payment = Payment(**data, created_by=current_user.id)
            db.session.add(payment)
            log_action("CREATE", "payment", data["receipt_number"], f"Payment {data['amount']} registered")
            db.session.commit()
            flash("پرداخت با موفقیت ثبت شد.", "success")
            return redirect(url_for("payments.list_payments"))
        except (ValueError, TypeError) as e:
            flash(str(e), "danger")
    return render_template("payment_form.html", payment=None, students=students)

@payments_bp.route("/<int:payment_id>/edit", methods=["GET", "POST"])
@login_required
def edit_payment(payment_id):
    payment = db.get_or_404(Payment, payment_id)
    students = Student.query.order_by(Student.first_name).all()
    if request.method == "POST":
        try:
            data = parse_payment(request.form)
            duplicate = Payment.query.filter(Payment.receipt_number == data["receipt_number"], Payment.id != payment.id).first()
            if duplicate: raise ValueError("شماره رسید تکراری است.")
            for key, value in data.items(): setattr(payment, key, value)
            log_action("UPDATE", "payment", payment.id, f"Updated receipt {payment.receipt_number}")
            db.session.commit()
            flash("پرداخت به‌روزرسانی شد.", "success")
            return redirect(url_for("payments.list_payments"))
        except (ValueError, TypeError) as e:
            flash(str(e), "danger")
    return render_template("payment_form.html", payment=payment, students=students)

@payments_bp.post("/<int:payment_id>/delete")
@login_required
def delete_payment(payment_id):
    payment = db.get_or_404(Payment, payment_id)
    receipt = payment.receipt_number
    db.session.delete(payment)
    log_action("DELETE", "payment", payment_id, f"Deleted receipt {receipt}")
    db.session.commit()
    flash("پرداخت حذف شد.", "warning")
    return redirect(url_for("payments.list_payments"))
