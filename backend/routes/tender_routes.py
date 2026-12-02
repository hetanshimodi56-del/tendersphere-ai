"""Tender discovery, authority lifecycle, corrigendums, amendment history, favourites, and document vault routes."""

from datetime import datetime, timedelta, timezone
import json
import os
import uuid
from flask import Blueprint, current_app, g, jsonify, request, send_from_directory
from sqlalchemy import or_
from werkzeug.utils import secure_filename
from auth import load_optional_user, login_required, record_audit, role_required
from extensions import db
from models import (
    AmendmentHistory,
    Bid,
    Corrigendum,
    Document,
    FavouriteTender,
    TENDER_STATUSES,
    Tender,
    User,
)
from services import create_notification, extract_text_from_file
from utils import (
    paginate_query,
    parse_iso_datetime,
    parse_non_negative_float,
    parse_non_negative_int,
)

tender_bp = Blueprint("tenders", __name__, url_prefix="/api")

INTERNAL_ROLES = ("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")


def _can_view_drafts(user) -> bool:
    return user is not None and user.role in ("super_admin", "tender_authority")


def _allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def _record_amendment(tender_id: int, field_name: str, old_val, new_val, corrigendum_id=None):
    db.session.add(
        AmendmentHistory(
            tender_id=tender_id,
            corrigendum_id=corrigendum_id,
            field_name=field_name,
            old_value=None if old_val is None else str(old_val),
            new_value=None if new_val is None else str(new_val),
            changed_by=g.current_user.id,
        )
    )


def _notify_interested_users(tender: Tender, title: str, message: str, notif_type: str):
    bidder_ids = {b.bidder_id for b in tender.bids}
    fav_ids = {f.user_id for f in FavouriteTender.query.filter_by(tender_id=tender.id).all()}
    target_ids = bidder_ids | fav_ids
    if not target_ids:
        return
    users = User.query.filter(User.id.in_(target_ids)).all()
    for u in users:
        create_notification(u.id, message, notification_type=notif_type, title=title, tender_id=tender.id, to_email=u.email)


@tender_bp.get("/tenders")
def list_tenders():
    user = load_optional_user()
    q = (request.args.get("q") or "").strip()
    department = (request.args.get("department") or "").strip()
    category = (request.args.get("category") or "").strip()
    state = (request.args.get("state") or "").strip()
    city = (request.args.get("city") or "").strip()
    location = (request.args.get("location") or "").strip()
    status = (request.args.get("status") or "").strip()
    min_value = request.args.get("min_value", type=float)
    max_value = request.args.get("max_value", type=float)
    closing_before = request.args.get("closing_before")
    closing_after = request.args.get("closing_after")
    favourites_only = request.args.get("favourites_only", "").lower() in ("1", "true", "yes")
    sort_by = (request.args.get("sort_by") or "created_at").strip()
    sort_dir = (request.args.get("sort_dir") or "desc").strip().lower()
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=12, type=int)

    query = Tender.query
    if not _can_view_drafts(user):
        query = query.filter(Tender.status != "Draft")

    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Tender.tender_number.ilike(pattern),
                Tender.title.ilike(pattern),
                Tender.department.ilike(pattern),
                Tender.category.ilike(pattern),
                Tender.state.ilike(pattern),
                Tender.city.ilike(pattern),
                Tender.location.ilike(pattern),
                Tender.description.ilike(pattern),
            )
        )
    if department:
        query = query.filter(Tender.department.ilike(f"%{department}%"))
    if category:
        query = query.filter(Tender.category.ilike(f"%{category}%"))
    if state:
        query = query.filter(Tender.state.ilike(f"%{state}%"))
    if city:
        query = query.filter(Tender.city.ilike(f"%{city}%"))
    if location:
        query = query.filter(
            or_(
                Tender.location.ilike(f"%{location}%"),
                Tender.state.ilike(f"%{location}%"),
                Tender.city.ilike(f"%{location}%"),
            )
        )
    if status:
        if status == "Draft" and not _can_view_drafts(user):
            return jsonify({"tenders": [], "pagination": {"page": 1, "per_page": per_page, "total": 0, "pages": 1}}), 200
        query = query.filter(Tender.status == status)
    if min_value is not None:
        query = query.filter(Tender.estimated_value >= min_value)
    if max_value is not None:
        query = query.filter(Tender.estimated_value <= max_value)
    if closing_before:
        dt = parse_iso_datetime(closing_before)
        if dt:
            query = query.filter(Tender.deadline <= dt)
    if closing_after:
        dt = parse_iso_datetime(closing_after)
        if dt:
            query = query.filter(Tender.deadline >= dt)

    fav_ids = set()
    if user:
        fav_ids = {f.tender_id for f in FavouriteTender.query.filter_by(user_id=user.id).all()}
        if favourites_only:
            if not fav_ids:
                return jsonify({"tenders": [], "pagination": {"page": 1, "per_page": per_page, "total": 0, "pages": 1}}), 200
            query = query.filter(Tender.id.in_(fav_ids))

    sort_col_map = {
        "deadline": Tender.deadline,
        "estimated_value": Tender.estimated_value,
        "created_at": Tender.created_at,
        "title": Tender.title,
    }
    sort_col = sort_col_map.get(sort_by, Tender.created_at)
    query = query.order_by(sort_col.asc() if sort_dir == "asc" else sort_col.desc(), Tender.id.desc())

    result = paginate_query(query, page, per_page)
    tenders_payload = []
    for t in result["items"]:
        d = t.to_dict()
        d["is_favourite"] = t.id in fav_ids
        tenders_payload.append(d)

    return jsonify({
        "tenders": tenders_payload,
        "pagination": {k: v for k, v in result.items() if k != "items"},
    }), 200


@tender_bp.get("/public/tenders")
def public_portal_tenders():
    """Public Viewer Portal endpoint — returns published/active tenders without private bidder data."""
    q = (request.args.get("q") or "").strip()
    state = (request.args.get("state") or "").strip()
    category = (request.args.get("category") or "").strip()
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=12, type=int)

    query = Tender.query.filter(Tender.status != "Draft", Tender.is_public.is_(True))
    if q:
        pattern = f"%{q}%"
        query = query.filter(
            or_(
                Tender.tender_number.ilike(pattern),
                Tender.title.ilike(pattern),
                Tender.department.ilike(pattern),
                Tender.description.ilike(pattern),
            )
        )
    if state:
        query = query.filter(Tender.state.ilike(f"%{state}%"))
    if category:
        query = query.filter(Tender.category.ilike(f"%{category}%"))

    query = query.order_by(Tender.publication_date.desc(), Tender.id.desc())
    result = paginate_query(query, page, per_page)
    sanitized = []
    for t in result["items"]:
        d = t.to_dict()
        d.pop("bid_count", None)
        sanitized.append(d)
    return jsonify({
        "tenders": sanitized,
        "pagination": {k: v for k, v in result.items() if k != "items"},
    }), 200


@tender_bp.post("/tenders")
@role_required("super_admin", "tender_authority")
def create_tender():
    data = request.get_json(silent=True) or {}
    tender_number = (data.get("tender_number") or "").strip()
    title = (data.get("title") or "").strip()
    department = (data.get("department") or "").strip()
    category = (data.get("category") or "").strip()
    state = (data.get("state") or "").strip() or None
    city = (data.get("city") or "").strip() or None
    location = (data.get("location") or "").strip() or (f"{city}, {state}" if city and state else state or city or "")
    description = (data.get("description") or "").strip()
    status = (data.get("status") or "Draft").strip()

    if not all([tender_number, title, department, category, location, description]):
        return jsonify({
            "error": "tender_number, title, department, category, location, and description are required."
        }), 400

    if status not in TENDER_STATUSES:
        return jsonify({"error": f"Invalid status. Allowed: {', '.join(TENDER_STATUSES)}"}), 400

    if Tender.query.filter_by(tender_number=tender_number).first():
        return jsonify({"error": "A tender with this tender_number already exists."}), 409

    try:
        deadline = parse_iso_datetime(data.get("deadline"))
        if not deadline:
            return jsonify({"error": "A valid deadline ISO date/datetime is required."}), 400
        estimated_value = parse_non_negative_float(data.get("estimated_value"), "estimated_value", default=0.0)
        emd_amount = parse_non_negative_float(data.get("emd_amount"), "emd_amount", default=0.0)
        tender_fee = parse_non_negative_float(data.get("tender_fee"), "tender_fee", default=0.0)
        min_turnover = parse_non_negative_float(data.get("min_turnover"), "min_turnover", default=0.0)
        min_experience_years = parse_non_negative_int(
            data.get("min_experience_years"), "min_experience_years", default=0
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    pub_date = parse_iso_datetime(data.get("publication_date")) if data.get("publication_date") else None
    if status == "Published" and pub_date is None:
        pub_date = datetime.now(timezone.utc)

    tender = Tender(
        tender_number=tender_number,
        title=title,
        department_id=data.get("department_id") or None,
        department=department,
        category_id=data.get("category_id") or None,
        category=category,
        state=state,
        city=city,
        location=location,
        description=description,
        eligibility_criteria=(data.get("eligibility_criteria") or "").strip() or None,
        min_turnover=min_turnover,
        min_experience_years=min_experience_years,
        required_certifications=(data.get("required_certifications") or "").strip() or None,
        estimated_value=estimated_value,
        emd_amount=emd_amount,
        tender_fee=tender_fee,
        publication_date=pub_date,
        deadline=deadline,
        status=status,
        is_public=bool(data.get("is_public", True)),
        assigned_evaluator_id=data.get("assigned_evaluator_id") or None,
        created_by=g.current_user.id,
    )
    db.session.add(tender)
    db.session.flush()

    record_audit("CREATE_TENDER", "tender", tender.id, f"Created tender {tender.tender_number} ({tender.status}).")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True)}), 201


@tender_bp.get("/tenders/<int:tender_id>")
def get_tender(tender_id: int):
    user = load_optional_user()
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    if tender.status == "Draft" and not _can_view_drafts(user):
        return jsonify({"error": "You do not have permission to view draft tenders."}), 403

    payload = tender.to_dict(include_relations=True)

    # Public viewer / unauthenticated users only see public tender documents and no private bid info
    doc_query = Document.query.filter_by(owner_type="tender", owner_id=tender.id)
    if not user or user.role in ("public_viewer", "bidder"):
        doc_query = doc_query.filter_by(is_public=True)
    docs = doc_query.order_by(Document.created_at.desc()).all()
    payload["documents"] = [d.to_dict() for d in docs]

    if not user or user.role == "public_viewer":
        payload.pop("bid_count", None)

    if user:
        payload["is_favourite"] = (
            FavouriteTender.query.filter_by(user_id=user.id, tender_id=tender.id).first() is not None
        )
        if user.role == "bidder":
            my_bid = Bid.query.filter_by(tender_id=tender.id, bidder_id=user.id).first()
            payload["my_bid"] = my_bid.to_dict(include_evaluations=True) if my_bid else None

    return jsonify({"tender": payload}), 200


@tender_bp.put("/tenders/<int:tender_id>")
@role_required("super_admin", "tender_authority")
def update_tender(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    data = request.get_json(silent=True) or {}
    for text_field in ("title", "department", "category", "location", "description"):
        if text_field in data:
            val = (data[text_field] or "").strip()
            if not val:
                return jsonify({"error": f"{text_field} cannot be empty."}), 400
            old_val = getattr(tender, text_field)
            if old_val != val:
                _record_amendment(tender.id, text_field, old_val, val)
                setattr(tender, text_field, val)

    for opt_field in ("eligibility_criteria", "required_certifications", "state", "city", "cancellation_reason"):
        if opt_field in data:
            setattr(tender, opt_field, (data[opt_field] or "").strip() or None)

    if "is_public" in data:
        tender.is_public = bool(data["is_public"])
    if "assigned_evaluator_id" in data:
        tender.assigned_evaluator_id = data["assigned_evaluator_id"] or None

    try:
        for num_field in ("estimated_value", "emd_amount", "tender_fee", "min_turnover"):
            if num_field in data:
                new_num = parse_non_negative_float(data[num_field], num_field, default=0.0)
                old_num = getattr(tender, num_field)
                if old_num != new_num:
                    _record_amendment(tender.id, num_field, old_num, new_num)
                    setattr(tender, num_field, new_num)
        if "min_experience_years" in data:
            tender.min_experience_years = parse_non_negative_int(
                data["min_experience_years"], "min_experience_years", default=0
            )
        if "deadline" in data and data["deadline"]:
            new_dl = parse_iso_datetime(data["deadline"])
            if tender.deadline != new_dl:
                _record_amendment(tender.id, "deadline", tender.deadline.isoformat() if tender.deadline else None, new_dl.isoformat())
                tender.deadline = new_dl
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if "status" in data:
        new_status = (data["status"] or "").strip()
        if new_status not in TENDER_STATUSES:
            return jsonify({"error": f"Invalid status. Allowed: {', '.join(TENDER_STATUSES)}"}), 400
        if new_status == "Published" and tender.publication_date is None:
            tender.publication_date = datetime.now(timezone.utc)
        if tender.status != new_status:
            _record_amendment(tender.id, "status", tender.status, new_status)
            tender.status = new_status

    record_audit("UPDATE_TENDER", "tender", tender.id, f"Updated tender {tender.tender_number} (status={tender.status}).")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True)}), 200


@tender_bp.post("/tenders/<int:tender_id>/publish")
@role_required("super_admin", "tender_authority")
def publish_tender(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    old_status = tender.status
    tender.status = "Published"
    if not tender.publication_date:
        tender.publication_date = datetime.now(timezone.utc)
    _record_amendment(tender.id, "status", old_status, "Published")
    record_audit("PUBLISH_TENDER", "tender", tender.id, f"Published tender {tender.tender_number}.")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True)}), 200


@tender_bp.post("/tenders/<int:tender_id>/extend-deadline")
@role_required("super_admin", "tender_authority")
def extend_tender_deadline(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    data = request.get_json(silent=True) or {}
    try:
        new_dl = parse_iso_datetime(data.get("deadline"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    if not new_dl:
        return jsonify({"error": "Valid new deadline is required."}), 400

    old_dl = tender.deadline
    tender.deadline = new_dl
    _record_amendment(tender.id, "deadline", old_dl.isoformat() if old_dl else None, new_dl.isoformat())
    _notify_interested_users(
        tender,
        f"Deadline Extended: {tender.tender_number}",
        f"Submission deadline for {tender.tender_number} extended to {new_dl.strftime('%Y-%m-%d %H:%M UTC')}.",
        "deadline_extended",
    )
    record_audit("EXTEND_DEADLINE", "tender", tender.id, f"Extended deadline for {tender.tender_number} to {new_dl.isoformat()}.")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True)}), 200


@tender_bp.post("/tenders/<int:tender_id>/cancel")
@role_required("super_admin", "tender_authority")
def cancel_tender(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "Cancelled by procurement authority.").strip()
    old_status = tender.status
    tender.status = "Cancelled"
    tender.cancellation_reason = reason
    _record_amendment(tender.id, "status", old_status, "Cancelled")
    _notify_interested_users(
        tender,
        f"Tender Cancelled: {tender.tender_number}",
        f"Tender {tender.tender_number} ({tender.title}) has been cancelled. Reason: {reason}",
        "tender_cancelled",
    )
    record_audit("CANCEL_TENDER", "tender", tender.id, f"Cancelled tender {tender.tender_number}: {reason}")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True)}), 200


@tender_bp.post("/tenders/<int:tender_id>/favourite")
@login_required
def toggle_favourite_tender(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    existing = FavouriteTender.query.filter_by(user_id=g.current_user.id, tender_id=tender.id).first()
    if existing:
        db.session.delete(existing)
        is_fav = False
    else:
        db.session.add(FavouriteTender(user_id=g.current_user.id, tender_id=tender.id))
        is_fav = True
    db.session.commit()
    return jsonify({"tender_id": tender.id, "is_favourite": is_fav}), 200


@tender_bp.get("/tenders/<int:tender_id>/corrigendums")
def list_corrigendums(tender_id: int):
    user = load_optional_user()
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    if tender.status == "Draft" and not _can_view_drafts(user):
        return jsonify({"error": "Forbidden."}), 403

    return jsonify({
        "tender_id": tender.id,
        "tender_number": tender.tender_number,
        "corrigendums": [c.to_dict() for c in tender.corrigendums],
        "amendment_history": [a.to_dict() for a in tender.amendment_history],
    }), 200


@tender_bp.post("/tenders/<int:tender_id>/corrigendums")
@role_required("super_admin", "tender_authority")
def add_corrigendum(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    data = request.get_json(silent=True) or {}
    corrigendum_number = (data.get("corrigendum_number") or "").strip()
    description = (data.get("description") or "").strip()

    if not corrigendum_number or not description:
        return jsonify({"error": "corrigendum_number and description are required."}), 400

    revised_fields = {}
    try:
        pub_date = (
            parse_iso_datetime(data["publication_date"])
            if data.get("publication_date")
            else datetime.now(timezone.utc)
        )
        revised_deadline = parse_iso_datetime(data["revised_deadline"]) if data.get("revised_deadline") else None
        revised_value = (
            parse_non_negative_float(data["revised_estimated_value"], "revised_estimated_value")
            if data.get("revised_estimated_value") not in (None, "")
            else None
        )
        revised_emd = (
            parse_non_negative_float(data["revised_emd_amount"], "revised_emd_amount")
            if data.get("revised_emd_amount") not in (None, "")
            else None
        )
        revised_fee = (
            parse_non_negative_float(data["revised_tender_fee"], "revised_tender_fee")
            if data.get("revised_tender_fee") not in (None, "")
            else None
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    corrigendum = Corrigendum(
        tender_id=tender.id,
        corrigendum_number=corrigendum_number,
        publication_date=pub_date,
        description=description,
        revised_deadline=revised_deadline,
        revised_estimated_value=revised_value,
        revised_emd_amount=revised_emd,
        revised_tender_fee=revised_fee,
        attachment_name=(data.get("attachment_name") or "").strip() or None,
        document_id=data.get("document_id") or None,
        created_by=g.current_user.id,
    )
    db.session.add(corrigendum)
    db.session.flush()

    if revised_deadline is not None:
        old_dl = tender.deadline.isoformat() if tender.deadline else None
        revised_fields["deadline"] = {"previous": old_dl, "revised": revised_deadline.isoformat()}
        _record_amendment(tender.id, "deadline", old_dl, revised_deadline.isoformat(), corrigendum.id)
        tender.deadline = revised_deadline

    if revised_value is not None:
        revised_fields["estimated_value"] = {"previous": tender.estimated_value, "revised": revised_value}
        _record_amendment(tender.id, "estimated_value", tender.estimated_value, revised_value, corrigendum.id)
        tender.estimated_value = revised_value

    if revised_emd is not None:
        revised_fields["emd_amount"] = {"previous": tender.emd_amount, "revised": revised_emd}
        _record_amendment(tender.id, "emd_amount", tender.emd_amount, revised_emd, corrigendum.id)
        tender.emd_amount = revised_emd

    if revised_fee is not None:
        revised_fields["tender_fee"] = {"previous": tender.tender_fee, "revised": revised_fee}
        _record_amendment(tender.id, "tender_fee", tender.tender_fee, revised_fee, corrigendum.id)
        tender.tender_fee = revised_fee

    if tender.status == "Published":
        _record_amendment(tender.id, "status", "Published", "Amended", corrigendum.id)
        tender.status = "Amended"

    corrigendum.revised_fields_json = json.dumps(revised_fields) if revised_fields else None

    _notify_interested_users(
        tender,
        f"Corrigendum {corrigendum_number} — {tender.tender_number}",
        f"Corrigendum {corrigendum_number} published for {tender.tender_number}: {description}",
        "corrigendum",
    )

    record_audit(
        "CREATE_CORRIGENDUM",
        "corrigendum",
        corrigendum.id,
        f"Published {corrigendum_number} on tender {tender.tender_number}.",
    )
    db.session.commit()
    return jsonify({"corrigendum": corrigendum.to_dict(), "tender": tender.to_dict(include_relations=True)}), 201


def _save_document(owner_type: str, owner_id: int, default_category: str):
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    doc_category = (request.form.get("document_category") or (request.get_json(silent=True) or {}).get("document_category") or default_category).strip()
    is_public_raw = request.form.get("is_public") if "file" in request.files else (request.get_json(silent=True) or {}).get("is_public", True)
    is_public = str(is_public_raw).lower() not in ("false", "0", "no")
    expiry_raw = request.form.get("expiry_date") if "file" in request.files else (request.get_json(silent=True) or {}).get("expiry_date")
    expiry_date = parse_iso_datetime(expiry_raw) if expiry_raw else None

    extracted_text = None
    if "file" in request.files and request.files["file"].filename:
        file = request.files["file"]
        clean_name = secure_filename(file.filename)
        if not clean_name or not _allowed_file(clean_name):
            return None, ("Unsupported or invalid file extension.", 400)
        storage_key = f"{uuid.uuid4().hex}_{clean_name}"
        file_path = os.path.join(upload_dir, storage_key)
        file.save(file_path)
        file_size = os.path.getsize(file_path)
        mime_type = file.mimetype
        extracted_text = extract_text_from_file(file_path, clean_name)
    else:
        data = request.get_json(silent=True) or request.form or {}
        clean_name = secure_filename((data.get("file_name") or "").strip())
        if not clean_name:
            return None, ("Provide either a file upload or a valid file_name reference.", 400)
        storage_key = f"ref_{uuid.uuid4().hex}_{clean_name}"
        file_size = 0
        mime_type = "application/octet-stream"
        extracted_text = (data.get("extracted_text") or "").strip() or None

    existing_count = Document.query.filter_by(
        owner_type=owner_type, owner_id=owner_id, file_name=clean_name
    ).count()

    doc = Document(
        owner_type=owner_type,
        owner_id=owner_id,
        document_category=doc_category,
        file_name=clean_name,
        storage_key=storage_key,
        version=existing_count + 1,
        mime_type=mime_type,
        file_size=file_size,
        is_public=is_public,
        expiry_date=expiry_date,
        extracted_text=extracted_text,
        uploaded_by=g.current_user.id,
    )
    db.session.add(doc)
    db.session.flush()
    return doc, None


@tender_bp.get("/tenders/<int:tender_id>/documents")
def list_tender_documents(tender_id: int):
    user = load_optional_user()
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    if tender.status == "Draft" and not _can_view_drafts(user):
        return jsonify({"error": "Forbidden."}), 403

    query = Document.query.filter_by(owner_type="tender", owner_id=tender.id)
    if not user or user.role in ("public_viewer", "bidder"):
        query = query.filter_by(is_public=True)
    docs = query.order_by(Document.created_at.desc()).all()
    return jsonify({"documents": [d.to_dict() for d in docs]}), 200


@tender_bp.post("/tenders/<int:tender_id>/documents")
@role_required("super_admin", "tender_authority")
def upload_tender_document(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    doc, err = _save_document("tender", tender.id, "tender_document")
    if err:
        return jsonify({"error": err[0]}), err[1]

    record_audit("UPLOAD_DOCUMENT", "document", doc.id, f"Added document {doc.file_name} (v{doc.version}) to {tender.tender_number}.")
    db.session.commit()
    return jsonify({"document": doc.to_dict()}), 201


@tender_bp.get("/vault/documents")
@login_required
def list_vault_documents():
    """Document Vault listing with category, owner, and expiry-soon filtering."""
    user = g.current_user
    category = (request.args.get("document_category") or "").strip()
    owner_type = (request.args.get("owner_type") or "").strip()
    expiring_soon = request.args.get("expiring_soon", "").lower() in ("1", "true")

    query = Document.query
    if user.role == "public_viewer":
        query = query.filter_by(owner_type="tender", is_public=True)
    elif user.role == "bidder":
        company_id = user.company.id if user.company else -1
        query = query.filter(
            or_(
                (Document.owner_type == "tender") & (Document.is_public.is_(True)),
                (Document.owner_type == "company") & (Document.owner_id == company_id),
                Document.uploaded_by == user.id,
            )
        )

    if category:
        query = query.filter_by(document_category=category)
    if owner_type:
        query = query.filter_by(owner_type=owner_type)
    if expiring_soon:
        cutoff = datetime.now(timezone.utc) + timedelta(days=30)
        query = query.filter(Document.expiry_date.isnot(None), Document.expiry_date <= cutoff)

    docs = query.order_by(Document.created_at.desc()).all()
    now = datetime.now(timezone.utc)
    cutoff_30 = now + timedelta(days=30)
    expiring_alerts = [
        d.to_dict()
        for d in docs
        if d.expiry_date and (d.expiry_date if d.expiry_date.tzinfo else d.expiry_date.replace(tzinfo=timezone.utc)) <= cutoff_30
    ]
    return jsonify({"documents": [d.to_dict() for d in docs], "expiring_alerts": expiring_alerts}), 200


@tender_bp.post("/vault/documents")
@login_required
def upload_vault_document():
    """Upload company certificates, GST docs, bid docs, or tender docs to the Document Vault."""
    user = g.current_user
    if user.role == "public_viewer":
        return jsonify({"error": "Public viewers cannot upload documents."}), 403

    owner_type = (request.form.get("owner_type") or (request.get_json(silent=True) or {}).get("owner_type") or "company").strip()
    owner_id = request.form.get("owner_id") or (request.get_json(silent=True) or {}).get("owner_id")

    if owner_type == "company":
        if user.role == "bidder":
            if not user.company:
                return jsonify({"error": "Complete your company profile before uploading company documents."}), 400
            owner_id = user.company.id
        else:
            owner_id = int(owner_id or 0)
    elif owner_type in ("tender", "corrigendum") and user.role not in ("super_admin", "tender_authority"):
        return jsonify({"error": "Only Tender Authority or Super Admin can upload tender documents."}), 403
    else:
        owner_id = int(owner_id or user.id)

    doc, err = _save_document(owner_type, int(owner_id), "company_certificate")
    if err:
        return jsonify({"error": err[0]}), err[1]

    record_audit("VAULT_UPLOAD", "document", doc.id, f"Uploaded {doc.file_name} ({doc.document_category}) to Document Vault.")
    db.session.commit()
    return jsonify({"document": doc.to_dict()}), 201


@tender_bp.get("/documents/<int:doc_id>/preview")
@login_required
def preview_document(doc_id: int):
    doc = db.session.get(Document, doc_id)
    if not doc:
        return jsonify({"error": "Document not found."}), 404
    if doc.owner_type == "tender" and not doc.is_public and g.current_user.role in ("public_viewer", "bidder"):
        return jsonify({"error": "Forbidden."}), 403
    if doc.owner_type == "company" and g.current_user.role == "bidder":
        if not g.current_user.company or g.current_user.company.id != doc.owner_id:
            return jsonify({"error": "Forbidden."}), 403
    return jsonify({"document": doc.to_dict(include_text=True)}), 200


@tender_bp.get("/documents/<int:doc_id>/download")
@login_required
def download_document(doc_id: int):
    doc = db.session.get(Document, doc_id)
    if not doc:
        return jsonify({"error": "Document not found."}), 404

    if doc.owner_type == "tender":
        tender = db.session.get(Tender, doc.owner_id)
        if tender and tender.status == "Draft" and not _can_view_drafts(g.current_user):
            return jsonify({"error": "Forbidden."}), 403
        if not doc.is_public and g.current_user.role in ("public_viewer", "bidder"):
            return jsonify({"error": "Forbidden."}), 403
    elif doc.owner_type == "company" and g.current_user.role == "bidder":
        if not g.current_user.company or g.current_user.company.id != doc.owner_id:
            return jsonify({"error": "Forbidden."}), 403

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    full_path = os.path.join(upload_dir, doc.storage_key)
    if not os.path.isfile(full_path):
        return jsonify({"error": "Document is a metadata reference with no stored binary file."}), 404

    return send_from_directory(upload_dir, doc.storage_key, as_attachment=True, download_name=doc.file_name)
