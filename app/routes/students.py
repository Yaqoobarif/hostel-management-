from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from sqlalchemy import or_
from ..extensions import db
from ..models import Student
from ..security import log_action

students_bp = Blueprint("students", __name__)

def parse_student(form):
    try:
        entry_date = datetime.strptime(form["dormitory_entry_date"], "%Y-%m-%d").date()
    except (KeyError, ValueError):
        raise ValueError("تاریخ ورود معتبر نیست.")
    return {
        "registration_number": form.get("registration_number", "").strip(),
        "first_name": form.get("first_name", "").strip(),
        "father_name": form.get("father_name", "").strip(),
        "room_number": form.get("room_number", "").strip(),
        "dormitory_entry_date": entry_date,
        "status": form.get("status", "active"),
    }

@students_bp.get("/")
@login_required
def list_students():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    query = Student.query
    if q:
        pattern = f"%{q}%"
        query = query.filter(or_(Student.registration_number.ilike(pattern), Student.first_name.ilike(pattern), Student.father_name.ilike(pattern), Student.room_number.ilike(pattern)))
    if status:
        query = query.filter(Student.status == status)
    students = query.order_by(Student.created_at.desc()).all()
    return render_template("students.html", students=students, q=q, status=status)

@students_bp.route("/new", methods=["GET", "POST"])
@login_required
def new_student():
    if request.method == "POST":
        try:
            data = parse_student(request.form)
            if not all([data["registration_number"], data["first_name"], data["father_name"], data["room_number"]]):
                raise ValueError("تمام فیلدهای ضروری را پر کنید.")
            if Student.query.filter_by(registration_number=data["registration_number"]).first():
                raise ValueError("شماره ثبت تکراری است.")
            student = Student(**data)
            db.session.add(student)
            log_action("CREATE", "student", data["registration_number"], f"Created student: {data['first_name']}")
            db.session.commit()
            flash("معلومات محصل ثبت شد.", "success")
            return redirect(url_for("students.list_students"))
        except ValueError as e:
            flash(str(e), "danger")
    return render_template("student_form.html", student=None)

@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)
    if request.method == "POST":
        try:
            data = parse_student(request.form)
            duplicate = Student.query.filter(Student.registration_number == data["registration_number"], Student.id != student.id).first()
            if duplicate:
                raise ValueError("شماره ثبت تکراری است.")
            for key, value in data.items():
                setattr(student, key, value)
            log_action("UPDATE", "student", student.id, f"Updated student: {student.first_name}")
            db.session.commit()
            flash("معلومات محصل به‌روزرسانی شد.", "success")
            return redirect(url_for("students.list_students"))
        except ValueError as e:
            flash(str(e), "danger")
    return render_template("student_form.html", student=student)

@students_bp.post("/<int:student_id>/delete")
@login_required
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    name = student.first_name
    db.session.delete(student)
    log_action("DELETE", "student", student_id, f"Deleted student: {name}")
    db.session.commit()
    flash("محصل و پرداخت‌های وابسته حذف شد.", "warning")
    return redirect(url_for("students.list_students"))
