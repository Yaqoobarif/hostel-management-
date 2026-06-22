from datetime import datetime
from zoneinfo import ZoneInfo
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db

KABUL = ZoneInfo("Asia/Kabul")

def kabul_now():
    return datetime.now(KABUL)

class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=kabul_now)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=kabul_now, onupdate=kabul_now)

class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="accountant", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    payments = db.relationship("Payment", back_populates="created_by_user", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    @property
    def is_admin(self):
        return self.role == "admin"

class Student(TimestampMixin, db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    registration_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(120), nullable=False, index=True)
    father_name = db.Column(db.String(120), nullable=False)
    room_number = db.Column(db.String(30), nullable=False, index=True)
    dormitory_entry_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="active", index=True)
    payments = db.relationship("Payment", back_populates="student", lazy=True, cascade="all, delete-orphan")

    @property
    def full_name(self):
        return self.first_name

class Payment(TimestampMixin, db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    receipt_number = db.Column(db.String(80), unique=True, nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    fee_type = db.Column(db.String(80), nullable=False, index=True)
    paid_at = db.Column(db.DateTime(timezone=True), nullable=False, default=kabul_now, index=True)
    payment_method = db.Column(db.String(50), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    student = db.relationship("Student", back_populates="payments")
    created_by_user = db.relationship("User", back_populates="payments")

class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    entity_type = db.Column(db.String(80), nullable=False, index=True)
    entity_id = db.Column(db.String(80), nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=kabul_now, index=True)
    user = db.relationship("User")
