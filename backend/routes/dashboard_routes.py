"""Health check, role-specific dashboard summary, analytics, and PDF/Excel report exports."""

from datetime import datetime, timedelta, timezone
import io
from flask import Blueprint, Response, g, jsonify
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import func, text
from auth import login_required, role_required
from extensions import db
from models import (
    AuditLog,
    Bid,
    Company,
    Corrigendum,
    EMDPayment,
    Evaluation,
    Tender,
    User,
)

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.get("/health")
def health_check():
    db_status = "connected"
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    status_code = 200 if db_status == "connected" else 503
    return jsonify({
        "status": "ok" if db_status == "connected" else "degraded",
        "service": "TenderSphere AI API",
        "database": db_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }), status_code


@dashboard_bp.get("/dashboard/summary")
@login_required
def dashboard_summary():
    user = g.current_user
    now = datetime.now(timezone.utc)
    upcoming_cutoff = now + timedelta(days=14)

    is_internal = user.role in ("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
    tender_query = Tender.query
    if not is_internal:
        tender_query = tender_query.filter(Tender.status != "Draft")

    total_tenders = tender_query.count()
    active_tenders = tender_query.filter(Tender.status.in_(("Published", "Amended"))).count()
    amended_tenders = tender_query.filter(Tender.status == "Amended").count()
    upcoming_deadlines = (
        tender_query.filter(
            Tender.status.in_(("Published", "Amended")),
            Tender.deadline >= now,
            Tender.deadline <= upcoming_cutoff,
        )
        .order_by(Tender.deadline.asc())
        .limit(5)
        .all()
    )

    status_rows = (
        tender_query.with_entities(Tender.status, func.count(Tender.id))
        .group_by(Tender.status)
        .all()
    )
    status_breakdown = {status: count for status, count in status_rows}

    if user.role == "bidder":
        bids_count = Bid.query.filter_by(bidder_id=user.id).count()
        recent_bids = (
            Bid.query.filter_by(bidder_id=user.id)
            .order_by(Bid.submitted_at.desc())
            .limit(5)
            .all()
        )
    elif user.role == "public_viewer":
        bids_count = 0
        recent_bids = []
    else:
        bids_count = Bid.query.count()
        recent_bids = Bid.query.order_by(Bid.submitted_at.desc()).limit(5).all()

    corrigendums_count = Corrigendum.query.count()

    recent_activity = []
    if is_internal:
        recent_activity = [
            log.to_dict()
            for log in AuditLog.query.order_by(AuditLog.created_at.desc()).limit(8).all()
        ]

    extra = {}
    if user.role == "super_admin":
        extra["total_users"] = User.query.count()
        extra["active_users"] = User.query.filter_by(is_active=True).count()
        extra["total_companies"] = Company.query.count()
    if user.role in ("technical_evaluator", "financial_evaluator"):
        eval_type = "technical" if user.role == "technical_evaluator" else "financial"
        extra["my_evaluations"] = Evaluation.query.filter_by(
            evaluator_id=user.id, evaluation_type=eval_type
        ).count()
        extra["pending_review_bids"] = Bid.query.filter(
            Bid.status.in_(("Submitted", "Under Review"))
        ).count()

    return jsonify({
        "role": user.role,
        "metrics": {
            "total_tenders": total_tenders,
            "active_tenders": active_tenders,
            "amended_tenders": amended_tenders,
            "bids_count": bids_count,
            "corrigendums_count": corrigendums_count,
            **extra,
        },
        "status_breakdown": status_breakdown,
        "upcoming_deadlines": [t.to_dict() for t in upcoming_deadlines],
        "recent_bids": [b.to_dict() for b in recent_bids],
        "recent_activity": recent_activity,
    }), 200


def _build_report_payload():
    by_status = [
        {"label": status, "count": count, "total_value": float(total or 0)}
        for status, count, total in (
            db.session.query(
                Tender.status,
                func.count(Tender.id),
                func.coalesce(func.sum(Tender.estimated_value), 0),
            )
            .group_by(Tender.status)
            .all()
        )
    ]

    by_department = [
        {"department": dept, "count": count, "total_value": float(total or 0)}
        for dept, count, total in (
            db.session.query(
                Tender.department,
                func.count(Tender.id),
                func.coalesce(func.sum(Tender.estimated_value), 0),
            )
            .group_by(Tender.department)
            .order_by(func.count(Tender.id).desc())
            .all()
        )
    ]

    by_state = [
        {"state": state or "Pan-India / Unspecified", "count": count, "total_value": float(total or 0)}
        for state, count, total in (
            db.session.query(
                Tender.state,
                func.count(Tender.id),
                func.coalesce(func.sum(Tender.estimated_value), 0),
            )
            .group_by(Tender.state)
            .order_by(func.count(Tender.id).desc())
            .all()
        )
    ]

    bid_stats = [
        {"status": status, "count": count}
        for status, count in (
            db.session.query(Bid.status, func.count(Bid.id)).group_by(Bid.status).all()
        )
    ]

    emd_collected = float(
        db.session.query(func.coalesce(func.sum(EMDPayment.amount), 0))
        .filter(EMDPayment.status.in_(("Paid", "Verified")))
        .scalar()
        or 0
    )
    emd_refunded = float(
        db.session.query(func.coalesce(func.sum(EMDPayment.amount), 0))
        .filter(EMDPayment.status == "Refunded")
        .scalar()
        or 0
    )

    return {
        "tenders_by_status": by_status,
        "tenders_by_department": by_department,
        "tenders_by_state": by_state,
        "bids_by_status": bid_stats,
        "total_tenders": Tender.query.count(),
        "total_companies": Company.query.count(),
        "total_corrigendums": Corrigendum.query.count(),
        "total_evaluations": Evaluation.query.count(),
        "emd_collected": emd_collected,
        "emd_refunded": emd_refunded,
    }


@dashboard_bp.get("/reports/overview")
@role_required("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
def reports_overview():
    return jsonify(_build_report_payload()), 200


@dashboard_bp.get("/reports/export/excel")
@role_required("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
def export_report_excel():
    report = _build_report_payload()
    wb = Workbook()

    ws = wb.active
    ws.title = "Summary"
    ws.append(["Metric", "Value"])
    ws.append(["Total Tenders", report["total_tenders"]])
    ws.append(["Total Registered Companies", report["total_companies"]])
    ws.append(["Total Corrigendums", report["total_corrigendums"]])
    ws.append(["Total Evaluations", report["total_evaluations"]])
    ws.append(["EMD / Fees Collected (INR)", report["emd_collected"]])
    ws.append(["EMD / Fees Refunded (INR)", report["emd_refunded"]])

    ws_status = wb.create_sheet("By Status")
    ws_status.append(["Status", "Tender Count", "Total Estimated Value (INR)"])
    for row in report["tenders_by_status"]:
        ws_status.append([row["label"], row["count"], row["total_value"]])

    ws_dept = wb.create_sheet("By Department")
    ws_dept.append(["Department", "Tender Count", "Total Estimated Value (INR)"])
    for row in report["tenders_by_department"]:
        ws_dept.append([row["department"], row["count"], row["total_value"]])

    ws_state = wb.create_sheet("By State")
    ws_state.append(["State", "Tender Count", "Total Estimated Value (INR)"])
    for row in report["tenders_by_state"]:
        ws_state.append([row["state"], row["count"], row["total_value"]])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=tendersphere_analytics.xlsx"},
    )


@dashboard_bp.get("/reports/export/pdf")
@role_required("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
def export_report_pdf():
    report = _build_report_payload()
    buf = io.BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 50

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(45, y, "TenderSphere AI — Procurement Analytics Report")
    y -= 20
    pdf.setFont("Helvetica", 9)
    pdf.drawString(45, y, f"Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    y -= 28

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(45, y, "Platform Totals")
    y -= 16
    pdf.setFont("Helvetica", 10)
    for label, val in [
        ("Total Tenders", report["total_tenders"]),
        ("Registered Companies", report["total_companies"]),
        ("Corrigendums Issued", report["total_corrigendums"]),
        ("Evaluations Recorded", report["total_evaluations"]),
        ("EMD / Fees Collected", f"INR {report['emd_collected']:,.2f}"),
        ("EMD / Fees Refunded", f"INR {report['emd_refunded']:,.2f}"),
    ]:
        pdf.drawString(55, y, f"{label}: {val}")
        y -= 15

    y -= 12
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(45, y, "Tenders by Status")
    y -= 16
    pdf.setFont("Helvetica", 10)
    for row in report["tenders_by_status"]:
        pdf.drawString(55, y, f"{row['label']}: {row['count']} tender(s) — INR {row['total_value']:,.2f}")
        y -= 15

    y -= 12
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(45, y, "Tenders by State")
    y -= 16
    pdf.setFont("Helvetica", 10)
    for row in report["tenders_by_state"][:10]:
        if y < 60:
            pdf.showPage()
            y = height - 50
            pdf.setFont("Helvetica", 10)
        pdf.drawString(55, y, f"{row['state']}: {row['count']} tender(s) — INR {row['total_value']:,.2f}")
        y -= 15

    pdf.save()
    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/pdf",
        headers={"Content-Disposition": "attachment; filename=tendersphere_analytics.pdf"},
    )
