"""CRM, company enquiries, lead management, follow-ups, and communication history routes."""

from flask import Blueprint, g, jsonify, request
from auth import record_audit, role_required
from extensions import db
from models import CRMCommunication, CRMLead, CRM_STATUSES
from utils import parse_iso_datetime

crm_bp = Blueprint("crm", __name__, url_prefix="/api/crm")


@crm_bp.get("/leads")
@role_required("super_admin", "tender_authority")
def list_leads():
    status = (request.args.get("status") or "").strip()
    q = (request.args.get("q") or "").strip()

    query = CRMLead.query
    if status:
        query = query.filter_by(status=status)
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            (CRMLead.company_name.ilike(pattern))
            | (CRMLead.contact_person.ilike(pattern))
            | (CRMLead.enquiry_subject.ilike(pattern))
        )

    leads = query.order_by(CRMLead.updated_at.desc()).all()
    return jsonify({"leads": [l.to_dict(include_comms=True) for l in leads]}), 200


@crm_bp.post("/leads")
@role_required("super_admin", "tender_authority")
def create_lead():
    data = request.get_json(silent=True) or {}
    company_name = (data.get("company_name") or "").strip()
    contact_person = (data.get("contact_person") or "").strip()
    email = (data.get("email") or "").strip()
    enquiry_subject = (data.get("enquiry_subject") or "").strip()

    if not all([company_name, contact_person, email, enquiry_subject]):
        return jsonify({"error": "company_name, contact_person, email, and enquiry_subject are required."}), 400

    status = (data.get("status") or "New").strip()
    if status not in CRM_STATUSES:
        return jsonify({"error": f"Invalid status. Allowed: {', '.join(CRM_STATUSES)}"}), 400

    try:
        next_follow_up = parse_iso_datetime(data["next_follow_up"]) if data.get("next_follow_up") else None
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    lead = CRMLead(
        company_id=data.get("company_id") or None,
        company_name=company_name,
        contact_person=contact_person,
        email=email,
        phone=(data.get("phone") or "").strip() or None,
        state=(data.get("state") or "").strip() or None,
        city=(data.get("city") or "").strip() or None,
        enquiry_subject=enquiry_subject,
        status=status,
        assigned_to=data.get("assigned_to") or g.current_user.id,
        next_follow_up=next_follow_up,
        notes=(data.get("notes") or "").strip() or None,
    )
    db.session.add(lead)
    db.session.flush()
    record_audit("CREATE_CRM_LEAD", "crm_lead", lead.id, f"Created CRM lead for {company_name}: {enquiry_subject}")
    db.session.commit()
    return jsonify({"lead": lead.to_dict(include_comms=True)}), 201


@crm_bp.put("/leads/<int:lead_id>")
@role_required("super_admin", "tender_authority")
def update_lead(lead_id: int):
    lead = db.session.get(CRMLead, lead_id)
    if not lead:
        return jsonify({"error": "CRM lead not found."}), 404

    data = request.get_json(silent=True) or {}
    if "status" in data:
        status = (data["status"] or "").strip()
        if status not in CRM_STATUSES:
            return jsonify({"error": f"Invalid status. Allowed: {', '.join(CRM_STATUSES)}"}), 400
        lead.status = status
    if "notes" in data:
        lead.notes = (data["notes"] or "").strip() or None
    if "next_follow_up" in data:
        try:
            lead.next_follow_up = parse_iso_datetime(data["next_follow_up"]) if data["next_follow_up"] else None
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    record_audit("UPDATE_CRM_LEAD", "crm_lead", lead.id, f"Updated CRM lead #{lead.id} ({lead.status}).")
    db.session.commit()
    return jsonify({"lead": lead.to_dict(include_comms=True)}), 200


@crm_bp.post("/leads/<int:lead_id>/communications")
@role_required("super_admin", "tender_authority")
def add_communication(lead_id: int):
    lead = db.session.get(CRMLead, lead_id)
    if not lead:
        return jsonify({"error": "CRM lead not found."}), 404

    data = request.get_json(silent=True) or {}
    summary = (data.get("summary") or "").strip()
    channel = (data.get("channel") or "Email").strip()
    if not summary:
        return jsonify({"error": "Communication summary is required."}), 400

    comm = CRMCommunication(
        lead_id=lead.id,
        user_id=g.current_user.id,
        channel=channel,
        summary=summary,
    )
    db.session.add(comm)
    record_audit("CRM_COMMUNICATION", "crm_lead", lead.id, f"Logged {channel} communication on lead {lead.company_name}.")
    db.session.commit()
    return jsonify({"communication": comm.to_dict(), "lead": lead.to_dict(include_comms=True)}), 201
