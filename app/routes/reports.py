from io import BytesIO
from datetime import datetime
from flask import Blueprint, render_template, request, send_file
from flask_login import login_required
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.pdfbase.pdfmetrics import stringWidth
from sqlalchemy import func
from ..extensions import db
from ..models import Payment, Student

reports_bp = Blueprint("reports", __name__)

def filtered_payments(args):
    query = Payment.query.join(Student)
    date_from = args.get("date_from", "").strip()
    date_to = args.get("date_to", "").strip()
    fee_type = args.get("fee_type", "").strip()
    method = args.get("method", "").strip()
    if date_from:
        query = query.filter(Payment.paid_at >= datetime.strptime(date_from, "%Y-%m-%d"))
    if date_to:
        query = query.filter(Payment.paid_at < datetime.strptime(date_to, "%Y-%m-%d").replace(hour=23, minute=59, second=59))
    if fee_type: query = query.filter(Payment.fee_type == fee_type)
    if method: query = query.filter(Payment.payment_method == method)
    return query.order_by(Payment.paid_at.desc()).all()

@reports_bp.get("/")
@login_required
def report_page():
    payments = filtered_payments(request.args)
    total = sum((p.amount for p in payments), start=0)
    return render_template("reports.html", payments=payments, total=total, filters=request.args)

@reports_bp.get("/excel")
@login_required
def export_excel():
    payments = filtered_payments(request.args)
    wb = Workbook()
    ws = wb.active
    ws.title = "Revenue Report"
    headers = ["Receipt No.", "Student", "Registration No.", "Amount", "Fee Type", "Paid At (Kabul)", "Method", "Notes"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F766E")
        cell.alignment = Alignment(horizontal="center")
    for p in payments:
        ws.append([p.receipt_number, p.student.first_name, p.student.registration_number, float(p.amount), p.fee_type, p.paid_at.strftime("%Y-%m-%d %H:%M"), p.payment_method, p.notes or ""])
    ws.append(["", "", "TOTAL", float(sum((p.amount for p in payments), start=0)), "", "", "", ""])
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = min(max(len(str(c.value or "")) for c in col) + 3, 35)
    ws.freeze_panes = "A2"
    output = BytesIO()
    wb.save(output); output.seek(0)
    return send_file(output, as_attachment=True, download_name="dormitory_revenue_report.xlsx", mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@reports_bp.get("/pdf")
@login_required
def export_pdf():
    payments = filtered_payments(request.args)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=20, leftMargin=20, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    story = [Paragraph("Dormitory Revenue Report", styles["Title"]), Spacer(1, 12)]
    data = [["Receipt", "Student", "Reg. No.", "Amount", "Fee Type", "Paid At", "Method"]]
    for p in payments:
        data.append([p.receipt_number, p.student.first_name, p.student.registration_number, f"{p.amount:,.2f}", p.fee_type, p.paid_at.strftime("%Y-%m-%d %H:%M"), p.payment_method])
    total = sum((p.amount for p in payments), start=0)
    data.append(["", "", "TOTAL", f"{total:,.2f}", "", "", ""])
    table = Table(data, repeatRows=1, colWidths=[90, 110, 80, 75, 95, 110, 85])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#0F766E")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0,1), (-1,-2), [colors.white, colors.HexColor("#F8FAFC")]),
        ("BACKGROUND", (0,-1), (-1,-1), colors.HexColor("#DCFCE7")),
        ("FONTNAME", (0,-1), (-1,-1), "Helvetica-Bold"),
        ("ALIGN", (3,1), (3,-1), "RIGHT"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("FONTSIZE", (0,0), (-1,-1), 8),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
    ]))
    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="dormitory_revenue_report.pdf", mimetype="application/pdf")
