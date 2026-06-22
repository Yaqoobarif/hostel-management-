from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user
from sqlalchemy import func
from ..extensions import db
from ..models import User
from ..security import log_action

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter(func.lower(User.email) == email).first()
        if user and user.is_active and user.check_password(password):
            login_user(user, remember=bool(request.form.get("remember")))
            log_action("LOGIN", "user", user.id, "Successful login")
            db.session.commit()
            return redirect(request.args.get("next") or url_for("main.dashboard"))
        flash("ایمیل یا رمز عبور نادرست است، یا حساب غیرفعال می‌باشد.", "danger")
    return render_template("auth_login.html")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if len(name) < 3 or "@" not in email or len(password) < 8:
            flash("نام، ایمیل معتبر و رمز حداقل ۸ حرفی ضروری است.", "danger")
        elif password != confirm:
            flash("تأیید رمز عبور یکسان نیست.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("این ایمیل قبلاً ثبت شده است.", "warning")
        else:
            user = User(name=name, email=email, role="accountant", is_active=True)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("حساب شما ساخته شد. اکنون وارد شوید.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth_register.html")

@auth_bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        log_action("LOGOUT", "user", current_user.id, "User logged out")
        db.session.commit()
    logout_user()
    flash("با موفقیت خارج شدید.", "success")
    return redirect(url_for("auth.login"))
