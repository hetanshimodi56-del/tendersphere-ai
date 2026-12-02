"""AI assistant, tender summary, eligibility check, and Document Intelligence routes."""

import os
import uuid
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.utils import secure_filename
from ai_service import (
    analyze_document_text,
    answer_assistant_query,
    check_eligibility,
    compare_documents,
    recommend_tenders,
    summarize_tender,
)
from auth import login_required, record_audit
from extensions import db
from models import Bid, Document, DocumentAnalysis, Tender
from services import extract_text_from_file

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api")


def _authorized_tenders(user):
    query = Tender.query
    if user.role not in ("super_admin", "tender_authority"):
        query = query.filter(Tender.status != "Draft")
    return query.order_by(Tender.deadline.asc()).all()


@assistant_bp.post("/assistant/query")
@login_required
def query_assistant():
    data = request.get_json(silent=True) or {}
    prompt = data.get("query") or data.get("message") or ""
    visible_tenders = _authorized_tenders(g.current_user)
    user_bids = (
        Bid.query.filter_by(bidder_id=g.current_user.id).all()
        if g.current_user.role == "bidder"
        else []
    )
    response = answer_assistant_query(prompt, g.current_user, visible_tenders, user_bids)
    return jsonify(response), 200


@assistant_bp.get("/assistant/recommendations")
@login_required
def get_recommendations():
    visible_tenders = _authorized_tenders(g.current_user)
    recs = recommend_tenders(visible_tenders, g.current_user.company)
    return jsonify({"recommendations": recs}), 200


@assistant_bp.get("/tenders/<int:tender_id>/summary")
@login_required
def get_tender_summary(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    if tender.status == "Draft" and g.current_user.role not in ("super_admin", "tender_authority"):
        return jsonify({"error": "Forbidden."}), 403
    return jsonify({"summary": summarize_tender(tender)}), 200


@assistant_bp.post("/tenders/<int:tender_id>/eligibility-check")
@login_required
def run_eligibility_check(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    if tender.status == "Draft" and g.current_user.role not in ("super_admin", "tender_authority"):
        return jsonify({"error": "Forbidden."}), 403
    result = check_eligibility(tender, g.current_user.company)
    return jsonify({"eligibility": result}), 200


@assistant_bp.get("/doc-intelligence/history")
@login_required
def list_doc_analyses():
    query = DocumentAnalysis.query
    if g.current_user.role not in ("super_admin", "tender_authority"):
        query = query.filter_by(analyzed_by=g.current_user.id)
    items = query.order_by(DocumentAnalysis.created_at.desc()).limit(30).all()
    return jsonify({"analyses": [a.to_dict() for a in items]}), 200


@assistant_bp.post("/doc-intelligence/analyze")
@login_required
def analyze_document():
    """Upload PDF/DOCX/TXT or pass text/document_id to run AI Document Intelligence."""
    if g.current_user.role == "public_viewer":
        return jsonify({"error": "Public viewers cannot run document intelligence uploads."}), 403

    tender_id = request.form.get("tender_id") or (request.get_json(silent=True) or {}).get("tender_id")
    doc_id = request.form.get("document_id") or (request.get_json(silent=True) or {}).get("document_id")

    file_name = "Uploaded_Text_Snippet.txt"
    extracted_text = ""

    if "file" in request.files and request.files["file"].filename:
        f = request.files["file"]
        clean_name = secure_filename(f.filename)
        ext = clean_name.rsplit(".", 1)[-1].lower() if "." in clean_name else ""
        if ext not in ("pdf", "docx", "doc", "txt", "csv"):
            return jsonify({"error": "Upload PDF, DOCX, CSV, or TXT files for Document Intelligence."}), 400
        upload_dir = current_app.config["UPLOAD_FOLDER"]
        os.makedirs(upload_dir, exist_ok=True)
        storage_key = f"ai_{uuid.uuid4().hex}_{clean_name}"
        full_path = os.path.join(upload_dir, storage_key)
        f.save(full_path)
        file_name = clean_name
        extracted_text = extract_text_from_file(full_path, clean_name)

        doc = Document(
            owner_type="tender" if tender_id else "company",
            owner_id=int(tender_id or (g.current_user.company.id if g.current_user.company else g.current_user.id)),
            document_category="tender_document" if tender_id else "company_certificate",
            file_name=clean_name,
            storage_key=storage_key,
            version=1,
            mime_type=f.mimetype,
            file_size=os.path.getsize(full_path),
            is_public=bool(tender_id),
            extracted_text=extracted_text,
            uploaded_by=g.current_user.id,
        )
        db.session.add(doc)
        db.session.flush()
        doc_id = doc.id
    elif doc_id:
        doc = db.session.get(Document, int(doc_id))
        if not doc:
            return jsonify({"error": "Document not found."}), 404
        file_name = doc.file_name
        extracted_text = doc.extracted_text or ""
    else:
        data = request.get_json(silent=True) or {}
        file_name = (data.get("file_name") or "Pasted_Tender_Clause.txt").strip()
        extracted_text = (data.get("text") or "").strip()

    if not extracted_text:
        return jsonify({"error": "No readable text found in document or request payload."}), 400

    parsed = analyze_document_text(file_name, extracted_text)
    analysis = DocumentAnalysis(
        document_id=int(doc_id) if doc_id else None,
        tender_id=int(tender_id) if tender_id else None,
        file_name=file_name,
        extracted_text=extracted_text[:50000],
        summary=parsed["summary"],
        eligibility_conditions=parsed["eligibility_conditions"],
        emd_extracted=parsed["emd_extracted"],
        tender_fee_extracted=parsed["tender_fee_extracted"],
        deadline_extracted=parsed["deadline_extracted"],
        required_certificates=parsed["required_certificates"],
        important_clauses=parsed["important_clauses"],
        missing_info=parsed["missing_info"],
        analyzed_by=g.current_user.id,
    )
    db.session.add(analysis)
    db.session.flush()
    record_audit("ANALYZE_DOCUMENT", "document_analysis", analysis.id, f"Analyzed {file_name} with AI Document Intelligence.")
    db.session.commit()
    return jsonify({"analysis": analysis.to_dict()}), 201


@assistant_bp.post("/doc-intelligence/compare")
@login_required
def compare_analyzed_documents():
    data = request.get_json(silent=True) or {}
    id_a = data.get("analysis_id_a")
    id_b = data.get("analysis_id_b")
    a = db.session.get(DocumentAnalysis, id_a) if id_a else None
    b = db.session.get(DocumentAnalysis, id_b) if id_b else None
    if not a or not b:
        return jsonify({"error": "Valid analysis_id_a and analysis_id_b are required."}), 400

    diff = compare_documents(a.extracted_text, a.file_name, b.extracted_text, b.file_name)
    return jsonify({"comparison": diff}), 200
