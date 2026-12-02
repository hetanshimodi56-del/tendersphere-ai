"""Bid submission, withdrawal, evaluation, L1 ranking, award, and EMD/finance routes."""

from datetime import datetime, timezone
import json
import uuid
from flask import Blueprint, g, jsonify, request
from sqlalchemy import func
from auth import login_required, record_audit, role_required
from extensions import db
from models import (
    BID_STATUSES,
    Bid,
    Contract,
    EMDPayment,
    Evaluation,
    PAYMENT_STATUSES,
    Tender,
    Transaction,
    User,
)
from services import create_notification, get_setting
from utils import parse_non_negative_float

bid_bp = Blueprint("bids", __name__, url_prefix="/api")

EVAL_ROLES = ("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")


def _should_hide_financial(user, bid: Bid) -> bool:
    """Enforce financial confidentiality from technical evaluators while tender is still open."""
    if user.role == "technical_evaluator" and bid.tender and bid.tender.status in ("Published", "Amended"):
        return True
    return False


@bid_bp.get("/bids")
@login_required
def list_bids():
    user = g.current_user
    tender_id = request.args.get("tender_id", type=int)
    status = (request.args.get("status") or "").strip()

    if user.role == "public_viewer":
        return jsonify({"error": "Public viewers cannot access bid records."}), 403

    query = Bid.query
    if user.role == "bidder":
        query = query.filter_by(bidder_id=user.id)
    elif user.role not in EVAL_ROLES:
        return jsonify({"error": "Forbidden."}), 403

    if tender_id:
        query = query.filter_by(tender_id=tender_id)
    if status:
        query = query.filter_by(status=status)

    bids = query.order_by(Bid.submitted_at.desc()).all()
    return jsonify({
        "bids": [
            b.to_dict(include_evaluations=True, hide_financial=_should_hide_financial(user, b))
            for b in bids
        ]
    }), 200


@bid_bp.get("/tenders/<int:tender_id>/bids")
@role_required("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
def list_tender_bids(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    bids = Bid.query.filter_by(tender_id=tender.id).order_by(Bid.bid_amount.asc()).all()
    active_bids = [b for b in bids if b.status != "Withdrawn"]
    rank_map = {b.id: idx + 1 for idx, b in enumerate(active_bids)}

    serialized = []
    for b in bids:
        hide_fin = _should_hide_financial(g.current_user, b)
        item = b.to_dict(include_evaluations=True, hide_financial=hide_fin)
        item["financial_rank"] = None if hide_fin else rank_map.get(b.id)
        serialized.append(item)

    return jsonify({"tender": tender.to_dict(), "bids": serialized}), 200


@bid_bp.post("/tenders/<int:tender_id>/bids")
@role_required("bidder")
def submit_bid(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    if tender.status not in ("Published", "Amended"):
        return jsonify({"error": f"Bids cannot be submitted when tender status is '{tender.status}'."}), 400

    deadline = tender.deadline if tender.deadline.tzinfo else tender.deadline.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > deadline:
        return jsonify({"error": "The submission deadline for this tender has passed."}), 400

    existing = Bid.query.filter_by(tender_id=tender.id, bidder_id=g.current_user.id).first()
    if existing and existing.status != "Withdrawn":
        return jsonify({"error": "You have already submitted a bid for this tender."}), 409

    data = request.get_json(silent=True) or {}
    technical_proposal = (data.get("technical_proposal") or "").strip()
    if not technical_proposal:
        return jsonify({"error": "technical_proposal summary is required."}), 400

    try:
        bid_amount = parse_non_negative_float(data.get("bid_amount"), "bid_amount")
        if bid_amount is None or bid_amount <= 0:
            return jsonify({"error": "bid_amount must be greater than zero."}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    bid_ref = f"BID-{tender.id}-{g.current_user.id}-{uuid.uuid4().hex[:6].upper()}"
    bid = Bid(
        tender_id=tender.id,
        bidder_id=g.current_user.id,
        company_id=g.current_user.company.id if g.current_user.company else None,
        bid_reference=bid_ref,
        bid_amount=bid_amount,
        technical_proposal=technical_proposal,
        emd_reference=(data.get("emd_reference") or "").strip() or None,
        tender_fee_reference=(data.get("tender_fee_reference") or "").strip() or None,
        compliance_notes=(data.get("compliance_notes") or "").strip() or None,
        status="Submitted",
    )
    db.session.add(bid)
    db.session.flush()

    if tender.created_by:
        create_notification(
            tender.created_by,
            f"New bid {bid_ref} submitted for {tender.tender_number}.",
            notification_type="bid_submission",
            title=f"New Bid: {tender.tender_number}",
            tender_id=tender.id,
        )

    record_audit("SUBMIT_BID", "bid", bid.id, f"Submitted bid {bid_ref} for tender {tender.tender_number}.")
    db.session.commit()
    return jsonify({"bid": bid.to_dict(include_evaluations=True)}), 201


@bid_bp.post("/bids/<int:bid_id>/withdraw")
@role_required("bidder")
def withdraw_bid(bid_id: int):
    bid = db.session.get(Bid, bid_id)
    if not bid or bid.bidder_id != g.current_user.id:
        return jsonify({"error": "Bid not found."}), 404
    if bid.status in ("Withdrawn", "Awarded"):
        return jsonify({"error": f"Bid cannot be withdrawn when status is '{bid.status}'."}), 400
    if bid.tender:
        dl = bid.tender.deadline if bid.tender.deadline.tzinfo else bid.tender.deadline.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > dl or bid.tender.status in ("Closed", "Awarded", "Cancelled"):
            return jsonify({"error": "Bid withdrawal window has closed after tender deadline or closure."}), 400

    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "Withdrawn by bidder prior to deadline.").strip()
    bid.status = "Withdrawn"
    bid.withdrawal_reason = reason
    bid.withdrawn_at = datetime.now(timezone.utc)

    record_audit("WITHDRAW_BID", "bid", bid.id, f"Bidder withdrew bid {bid.bid_reference}: {reason}")
    db.session.commit()
    return jsonify({"bid": bid.to_dict(include_evaluations=True)}), 200


@bid_bp.put("/bids/<int:bid_id>/status")
@role_required("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
def update_bid_status(bid_id: int):
    bid = db.session.get(Bid, bid_id)
    if not bid:
        return jsonify({"error": "Bid not found."}), 404

    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip()
    if status not in BID_STATUSES:
        return jsonify({"error": f"Invalid bid status. Allowed: {', '.join(BID_STATUSES)}"}), 400

    bid.status = status
    create_notification(
        bid.bidder_id,
        f"Status of your bid {bid.bid_reference} changed to {status}.",
        notification_type="bid_status",
        title="Bid Status Updated",
        tender_id=bid.tender_id,
    )
    record_audit("UPDATE_BID_STATUS", "bid", bid.id, f"Updated bid {bid.bid_reference} status to {status}.")
    db.session.commit()
    return jsonify({"bid": bid.to_dict(include_evaluations=True)}), 200


@bid_bp.post("/tenders/<int:tender_id>/assign-evaluator")
@role_required("super_admin", "tender_authority")
def assign_evaluator(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404
    data = request.get_json(silent=True) or {}
    evaluator_id = data.get("evaluator_id")
    evaluator = db.session.get(User, evaluator_id) if evaluator_id else None
    if not evaluator or evaluator.role not in ("technical_evaluator", "financial_evaluator", "super_admin"):
        return jsonify({"error": "Valid evaluator user ID is required."}), 400

    tender.assigned_evaluator_id = evaluator.id
    create_notification(
        evaluator.id,
        f"You have been assigned to evaluate tender {tender.tender_number} ({tender.title}).",
        notification_type="evaluation_assigned",
        title="Evaluation Assigned",
        tender_id=tender.id,
        to_email=evaluator.email,
    )
    record_audit("ASSIGN_EVALUATOR", "tender", tender.id, f"Assigned evaluator {evaluator.email} to {tender.tender_number}.")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True)}), 200


@bid_bp.post("/bids/<int:bid_id>/evaluations")
@role_required("super_admin", "technical_evaluator", "financial_evaluator")
def add_evaluation(bid_id: int):
    bid = db.session.get(Bid, bid_id)
    if not bid:
        return jsonify({"error": "Bid not found."}), 404
    if bid.status == "Withdrawn":
        return jsonify({"error": "Cannot evaluate a withdrawn bid."}), 400

    data = request.get_json(silent=True) or {}
    eval_type = (data.get("evaluation_type") or "").strip().lower()
    if g.current_user.role == "technical_evaluator":
        eval_type = "technical"
    elif g.current_user.role == "financial_evaluator":
        eval_type = "financial"
    elif eval_type not in ("technical", "financial"):
        return jsonify({"error": "evaluation_type must be 'technical' or 'financial'."}), 400

    remarks = (data.get("remarks") or "").strip()
    if not remarks:
        return jsonify({"error": "remarks are required."}), 400

    try:
        score = parse_non_negative_float(data.get("score"), "score")
        if score is None or score > 100:
            return jsonify({"error": "score must be between 0 and 100."}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    recommendation = (data.get("recommendation") or "Qualified").strip()
    evaluation = Evaluation(
        bid_id=bid.id,
        evaluator_id=g.current_user.id,
        evaluation_type=eval_type,
        eligibility_verified=bool(data.get("eligibility_verified", True)),
        documents_verified=bool(data.get("documents_verified", True)),
        score=score,
        rank_order=data.get("rank_order") or None,
        remarks=remarks,
        recommendation=recommendation,
        approval_status="Pending",
    )
    db.session.add(evaluation)
    if bid.status == "Submitted":
        bid.status = "Under Review"
    if bid.tender and bid.tender.status in ("Published", "Amended", "Closed"):
        bid.tender.status = "Under Evaluation"

    db.session.flush()
    record_audit(
        "CREATE_EVALUATION",
        "evaluation",
        evaluation.id,
        f"Recorded {eval_type} evaluation (score={score}) for bid {bid.bid_reference}.",
    )
    db.session.commit()
    return jsonify({
        "evaluation": evaluation.to_dict(),
        "bid": bid.to_dict(include_evaluations=True, hide_financial=_should_hide_financial(g.current_user, bid)),
    }), 201


@bid_bp.post("/evaluations/<int:eval_id>/approve")
@role_required("super_admin", "tender_authority")
def approve_evaluation(eval_id: int):
    ev = db.session.get(Evaluation, eval_id)
    if not ev:
        return jsonify({"error": "Evaluation record not found."}), 404
    data = request.get_json(silent=True) or {}
    decision = (data.get("approval_status") or "Approved").strip()
    if decision not in ("Approved", "Rejected"):
        return jsonify({"error": "approval_status must be 'Approved' or 'Rejected'."}), 400

    ev.approval_status = decision
    ev.approved_by = g.current_user.id
    ev.approved_at = datetime.now(timezone.utc)
    if decision == "Approved" and ev.recommendation == "Qualified" and ev.bid:
        ev.bid.status = "Shortlisted"

    record_audit("APPROVE_EVALUATION", "evaluation", ev.id, f"Evaluation #{ev.id} marked {decision}.")
    db.session.commit()
    return jsonify({"evaluation": ev.to_dict()}), 200


@bid_bp.post("/tenders/<int:tender_id>/award")
@role_required("super_admin", "tender_authority")
def award_tender(tender_id: int):
    tender = db.session.get(Tender, tender_id)
    if not tender:
        return jsonify({"error": "Tender not found."}), 404

    data = request.get_json(silent=True) or {}
    bid_id = data.get("bid_id")
    bid = db.session.get(Bid, bid_id) if bid_id else None
    if not bid or bid.tender_id != tender.id or bid.status == "Withdrawn":
        return jsonify({"error": "Valid active bid_id belonging to this tender is required."}), 400

    if tender.contract:
        return jsonify({"error": "An award contract is already recorded for this tender."}), 409

    contract_ref = (data.get("contract_reference") or f"CNT-{tender.tender_number}").strip()
    for candidate in tender.bids:
        if candidate.status == "Withdrawn":
            continue
        candidate.status = "Awarded" if candidate.id == bid.id else "Rejected"

    tender.status = "Awarded"
    contract = Contract(
        tender_id=tender.id,
        awarded_bid_id=bid.id,
        contract_reference=contract_ref,
        start_date=datetime.now(timezone.utc),
        status="Active",
    )
    db.session.add(contract)
    create_notification(
        bid.bidder_id,
        f"Congratulations! Your bid {bid.bid_reference} was awarded for {tender.tender_number}.",
        notification_type="award",
        title=f"Contract Awarded: {tender.tender_number}",
        tender_id=tender.id,
        to_email=bid.bidder.email if bid.bidder else None,
    )
    record_audit("AWARD_TENDER", "tender", tender.id, f"Awarded {tender.tender_number} to bid {bid.bid_reference}.")
    db.session.commit()
    return jsonify({"tender": tender.to_dict(include_relations=True), "contract": contract.to_dict()}), 201


# --- Module 9: EMD & Finance Management ---

@bid_bp.get("/finance/payments")
@login_required
def list_payments():
    user = g.current_user
    if user.role == "public_viewer":
        return jsonify({"error": "Public viewers cannot access financial records."}), 403

    query = EMDPayment.query
    if user.role == "bidder":
        query = query.filter_by(user_id=user.id)

    status = (request.args.get("status") or "").strip()
    payment_type = (request.args.get("payment_type") or "").strip()
    if status:
        query = query.filter_by(status=status)
    if payment_type:
        query = query.filter_by(payment_type=payment_type)

    payments = query.order_by(EMDPayment.created_at.desc()).all()
    tx_query = Transaction.query
    if user.role == "bidder":
        tx_query = tx_query.filter_by(user_id=user.id)
    transactions = tx_query.order_by(Transaction.created_at.desc()).limit(50).all()

    return jsonify({
        "payments": [p.to_dict() for p in payments],
        "transactions": [t.to_dict() for t in transactions],
        "gateway_configured": bool(get_setting("payment_gateway_key_id", "")),
        "gateway_provider": get_setting("payment_gateway_provider", "razorpay"),
    }), 200


@bid_bp.post("/finance/payments")
@role_required("bidder", "super_admin", "tender_authority")
def create_payment():
    data = request.get_json(silent=True) or {}
    tender_id = data.get("tender_id")
    tender = db.session.get(Tender, tender_id) if tender_id else None
    if not tender:
        return jsonify({"error": "Valid tender_id is required."}), 404

    payment_type = (data.get("payment_type") or "EMD").strip()
    if payment_type not in ("EMD", "Tender Fee"):
        return jsonify({"error": "payment_type must be 'EMD' or 'Tender Fee'."}), 400

    payment_mode = (data.get("payment_mode") or "Online Gateway").strip()
    try:
        default_amt = tender.emd_amount if payment_type == "EMD" else (tender.tender_fee or 0.0)
        amount = parse_non_negative_float(data.get("amount"), "amount", default=default_amt)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if payment_mode != "MSME Exemption" and (amount is None or amount <= 0):
        return jsonify({"error": "Payment amount must be greater than zero unless MSME Exemption applies."}), 400

    gateway_key = get_setting("payment_gateway_key_id", "")
    provider = get_setting("payment_gateway_provider", "razorpay") if gateway_key else "sandbox_simulator"
    pay_ref = (data.get("payment_reference") or f"PAY-{tender.id}-{uuid.uuid4().hex[:8].upper()}").strip()

    payment = EMDPayment(
        tender_id=tender.id,
        bid_id=data.get("bid_id") or None,
        company_id=g.current_user.company.id if g.current_user.company else None,
        user_id=g.current_user.id,
        payment_type=payment_type,
        amount=amount or 0.0,
        payment_mode=payment_mode,
        gateway_provider=provider,
        payment_reference=pay_ref,
        status="Verified" if payment_mode == "MSME Exemption" else "Paid",
        remarks=(data.get("remarks") or "").strip() or None,
    )
    db.session.add(payment)
    db.session.flush()

    tx = Transaction(
        emd_payment_id=payment.id,
        user_id=g.current_user.id,
        transaction_ref=f"TXN-{uuid.uuid4().hex[:10].upper()}",
        amount=payment.amount,
        currency="INR",
        tx_type="Exemption" if payment_mode == "MSME Exemption" else "Debit",
        status="Success",
        gateway_payload=json.dumps({"provider": provider, "mode": payment_mode}),
    )
    db.session.add(tx)
    record_audit("CREATE_PAYMENT", "emd_payment", payment.id, f"Recorded {payment_type} payment {pay_ref} (INR {payment.amount:,.2f}).")
    db.session.commit()
    return jsonify({"payment": payment.to_dict(), "transaction": tx.to_dict()}), 201


@bid_bp.post("/finance/payments/<int:payment_id>/verify")
@role_required("super_admin", "tender_authority", "financial_evaluator")
def verify_payment(payment_id: int):
    payment = db.session.get(EMDPayment, payment_id)
    if not payment:
        return jsonify({"error": "Payment record not found."}), 404
    payment.status = "Verified"
    record_audit("VERIFY_PAYMENT", "emd_payment", payment.id, f"Verified payment {payment.payment_reference}.")
    db.session.commit()
    return jsonify({"payment": payment.to_dict()}), 200


@bid_bp.post("/finance/payments/<int:payment_id>/refund")
@role_required("super_admin", "tender_authority", "financial_evaluator")
def refund_payment(payment_id: int):
    payment = db.session.get(EMDPayment, payment_id)
    if not payment:
        return jsonify({"error": "Payment record not found."}), 404
    if payment.status == "Refunded":
        return jsonify({"error": "Payment is already refunded."}), 400

    refund_ref = f"RFD-{uuid.uuid4().hex[:8].upper()}"
    payment.status = "Refunded"
    payment.refund_reference = refund_ref
    payment.refunded_at = datetime.now(timezone.utc)

    tx = Transaction(
        emd_payment_id=payment.id,
        user_id=payment.user_id,
        transaction_ref=f"TXN-{uuid.uuid4().hex[:10].upper()}",
        amount=payment.amount,
        currency="INR",
        tx_type="Refund",
        status="Success",
        gateway_payload=json.dumps({"refund_ref": refund_ref}),
    )
    db.session.add(tx)
    create_notification(
        payment.user_id,
        f"EMD/Fee refund ({refund_ref}) of INR {payment.amount:,.2f} processed for {payment.payment_reference}.",
        notification_type="refund",
        title="Refund Processed",
        tender_id=payment.tender_id,
    )
    record_audit("REFUND_PAYMENT", "emd_payment", payment.id, f"Refunded {payment.payment_reference} via {refund_ref}.")
    db.session.commit()
    return jsonify({"payment": payment.to_dict(), "transaction": tx.to_dict()}), 200


@bid_bp.get("/finance/summary")
@role_required("super_admin", "tender_authority", "financial_evaluator")
def finance_summary():
    total_collected = db.session.query(func.coalesce(func.sum(EMDPayment.amount), 0)).filter(
        EMDPayment.status.in_(("Paid", "Verified"))
    ).scalar()
    total_refunded = db.session.query(func.coalesce(func.sum(EMDPayment.amount), 0)).filter(
        EMDPayment.status == "Refunded"
    ).scalar()
    by_status = [
        {"status": s, "count": c, "amount": float(a or 0)}
        for s, c, a in db.session.query(
            EMDPayment.status, func.count(EMDPayment.id), func.coalesce(func.sum(EMDPayment.amount), 0)
        ).group_by(EMDPayment.status).all()
    ]
    return jsonify({
        "total_collected": float(total_collected or 0),
        "total_refunded": float(total_refunded or 0),
        "by_status": by_status,
        "valid_statuses": list(PAYMENT_STATUSES),
    }), 200
