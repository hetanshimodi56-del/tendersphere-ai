"""Authentication, OTP/password reset, RBAC, admin catalog, complaints, notifications, and settings routes."""

from datetime import datetime, timedelta, timezone
import json
import secrets
from flask import Blueprint, Response, g, jsonify, request
from auth import create_access_token, login_required, record_audit, role_required
from extensions import db
from models import (
    AuditLog,
    COMPLAINT_STATUSES,
    Category,
    Company,
    Complaint,
    Department,
    Notification,
    OTPVerification,
    Permission,
    ROLES,
    Role,
    RolePermission,
    SystemSetting,
    Tender,
    User,
)
from services import create_notification, send_email_notification
from utils import paginate_query, parse_non_negative_float, parse_non_negative_int

auth_bp = Blueprint("auth", __name__, url_prefix="/api")


def _issue_otp(email: str, purpose: str, user_id=None):
    code = f"{secrets.randbelow(900000) + 100000}"
    otp = OTPVerification(
        user_id=user_id,
        email=email,
        purpose=purpose,
        otp_code=code,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
    )
    db.session.add(otp)
    send_email_notification(
        email,
        f"TenderSphere AI Verification Code ({purpose})",
        f"Your 6-digit TenderSphere AI verification code is: {code}. It expires in 15 minutes.",
    )
    return otp


@auth_bp.post("/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    if not user.is_active:
        return jsonify({"error": "This user account has been deactivated."}), 403

    user.last_login_at = datetime.now(timezone.utc)
    token = create_access_token(user)
    record_audit("LOGIN", "user", user.id, f"User {user.email} signed in.", user_id=user.id)
    db.session.commit()

    return jsonify({"access_token": token, "user": user.to_dict()}), 200


@auth_bp.post("/auth/logout")
@login_required
def logout():
    data = request.get_json(silent=True) or {}
    if data.get("logout_all"):
        g.current_user.session_version = (g.current_user.session_version or 1) + 1
    record_audit("LOGOUT", "user", g.current_user.id, f"User {g.current_user.email} signed out.")
    db.session.commit()
    return jsonify({"message": "Signed out successfully."}), 200


@auth_bp.post("/auth/register")
def register():
    """Public registration for Bidder / Company or Public Viewer accounts."""
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip() or None
    requested_role = (data.get("role") or "bidder").strip()

    if requested_role not in ("bidder", "public_viewer"):
        return jsonify({"error": "Self-registration is limited to bidder or public_viewer roles."}), 400
    if not name or not email or len(password) < 8:
        return jsonify({"error": "Name, email, and a password of at least 8 characters are required."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    user = User(
        name=name,
        email=email,
        phone=phone,
        role=requested_role,
        is_active=True,
        email_verified=False,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if requested_role == "bidder":
        company_name = (data.get("company_name") or f"{name} Enterprises").strip()
        reg_id = (data.get("registration_id") or f"REG-{user.id:05d}").strip()
        state = (data.get("state") or "Maharashtra").strip()
        city = (data.get("city") or "Mumbai").strip()
        company = Company(
            user_id=user.id,
            company_name=company_name,
            registration_id=reg_id,
            gstin=(data.get("gstin") or "").strip() or None,
            pan_number=(data.get("pan_number") or "").strip() or None,
            contact_email=email,
            phone=phone,
            sector=(data.get("sector") or "General Procurement").strip(),
            state=state,
            city=city,
            location=f"{city}, {state}",
        )
        db.session.add(company)

    otp = _issue_otp(email, "email_verify", user_id=user.id)
    record_audit("REGISTER", "user", user.id, f"Registered new {requested_role} account ({email}).", user_id=user.id)
    db.session.commit()

    token = create_access_token(user)
    return jsonify({
        "access_token": token,
        "user": user.to_dict(),
        "verification_otp_preview": otp.otp_code,
    }), 201


@auth_bp.post("/auth/request-otp")
def request_otp():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    purpose = (data.get("purpose") or "email_verify").strip()
    if purpose not in ("email_verify", "password_reset"):
        return jsonify({"error": "Invalid OTP purpose."}), 400
    if not email:
        return jsonify({"error": "Email is required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": "If an account exists for that email, an OTP has been generated."}), 200

    otp = _issue_otp(email, purpose, user_id=user.id)
    record_audit("REQUEST_OTP", "user", user.id, f"Generated {purpose} OTP for {email}.", user_id=user.id)
    db.session.commit()
    return jsonify({
        "message": "Verification OTP generated.",
        "otp_preview": otp.otp_code,
    }), 200


@auth_bp.post("/auth/verify-otp")
def verify_otp():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    otp_code = (data.get("otp_code") or "").strip()
    if not email or not otp_code:
        return jsonify({"error": "email and otp_code are required."}), 400

    now = datetime.now(timezone.utc)
    otp = (
        OTPVerification.query.filter_by(email=email, purpose="email_verify", otp_code=otp_code, used_at=None)
        .order_by(OTPVerification.created_at.desc())
        .first()
    )
    if not otp:
        return jsonify({"error": "Invalid OTP code."}), 400
    exp = otp.expires_at if otp.expires_at.tzinfo else otp.expires_at.replace(tzinfo=timezone.utc)
    if now > exp:
        return jsonify({"error": "OTP code has expired."}), 400

    otp.used_at = now
    user = User.query.filter_by(email=email).first()
    if user:
        user.email_verified = True
        record_audit("VERIFY_EMAIL", "user", user.id, f"Verified email via OTP for {email}.", user_id=user.id)
    db.session.commit()
    return jsonify({"message": "Email verified successfully.", "user": user.to_dict() if user else None}), 200


@auth_bp.post("/auth/forgot-password")
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"error": "Email is required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"message": "If an account exists, a password reset OTP has been generated."}), 200

    otp = _issue_otp(email, "password_reset", user_id=user.id)
    record_audit("FORGOT_PASSWORD", "user", user.id, f"Requested password reset OTP for {email}.", user_id=user.id)
    db.session.commit()
    return jsonify({
        "message": "Password reset OTP generated.",
        "otp_preview": otp.otp_code,
    }), 200


@auth_bp.post("/auth/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    otp_code = (data.get("otp_code") or "").strip()
    new_password = data.get("new_password") or ""

    if not email or not otp_code or len(new_password) < 8:
        return jsonify({"error": "email, otp_code, and new_password (min 8 chars) are required."}), 400

    now = datetime.now(timezone.utc)
    otp = (
        OTPVerification.query.filter_by(email=email, purpose="password_reset", otp_code=otp_code, used_at=None)
        .order_by(OTPVerification.created_at.desc())
        .first()
    )
    if not otp:
        return jsonify({"error": "Invalid reset OTP."}), 400
    exp = otp.expires_at if otp.expires_at.tzinfo else otp.expires_at.replace(tzinfo=timezone.utc)
    if now > exp:
        return jsonify({"error": "Reset OTP has expired."}), 400

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"error": "User not found."}), 404

    otp.used_at = now
    user.set_password(new_password)
    user.session_version = (user.session_version or 1) + 1
    record_audit("RESET_PASSWORD", "user", user.id, f"Password reset completed for {email}.", user_id=user.id)
    db.session.commit()
    return jsonify({"message": "Password has been reset. Please sign in with your new password."}), 200


@auth_bp.get("/auth/me")
@login_required
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200


@auth_bp.put("/auth/profile")
@login_required
def update_own_profile():
    data = request.get_json(silent=True) or {}
    user = g.current_user

    if "name" in data and (data["name"] or "").strip():
        user.name = data["name"].strip()
    if "phone" in data:
        user.phone = (data["phone"] or "").strip() or None
    if data.get("new_password"):
        current_pw = data.get("current_password") or ""
        if not user.check_password(current_pw):
            return jsonify({"error": "Current password is incorrect."}), 400
        if len(data["new_password"]) < 8:
            return jsonify({"error": "New password must be at least 8 characters."}), 400
        user.set_password(data["new_password"])
        user.session_version = (user.session_version or 1) + 1

    record_audit("UPDATE_PROFILE", "user", user.id, f"Updated user profile for {user.email}.")
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.get("/company/profile")
@login_required
def get_company_profile():
    company = g.current_user.company
    return jsonify({"company": company.to_dict() if company else None}), 200


@auth_bp.put("/company/profile")
@role_required("bidder", "super_admin")
def update_company_profile():
    data = request.get_json(silent=True) or {}
    company_name = (data.get("company_name") or "").strip()
    registration_id = (data.get("registration_id") or "").strip()

    if not company_name or not registration_id:
        return jsonify({"error": "company_name and registration_id are required."}), 400

    try:
        annual_turnover = parse_non_negative_float(data.get("annual_turnover"), "annual_turnover", default=0.0)
        years_experience = parse_non_negative_int(data.get("years_experience"), "years_experience", default=0)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    company = g.current_user.company
    if not company:
        company = Company(
            user_id=g.current_user.id,
            company_name=company_name,
            registration_id=registration_id,
            contact_email=(data.get("contact_email") or g.current_user.email).strip(),
        )
        db.session.add(company)
    else:
        company.company_name = company_name
        company.registration_id = registration_id
        company.contact_email = (data.get("contact_email") or company.contact_email).strip()

    company.gstin = (data.get("gstin") or "").strip() or None
    company.pan_number = (data.get("pan_number") or "").strip() or None
    company.phone = (data.get("phone") or "").strip() or None
    company.website = (data.get("website") or "").strip() or None
    company.sector = (data.get("sector") or "").strip() or None
    company.state = (data.get("state") or "").strip() or None
    company.city = (data.get("city") or "").strip() or None
    company.location = (data.get("location") or "").strip() or (
        f"{company.city}, {company.state}" if company.city and company.state else company.state or company.city
    )
    company.annual_turnover = annual_turnover
    company.years_experience = years_experience
    company.certifications = (data.get("certifications") or "").strip() or None
    company.msme_registered = bool(data.get("msme_registered", company.msme_registered))

    db.session.flush()
    record_audit("UPDATE_COMPANY_PROFILE", "company", company.id, f"Updated profile for {company.company_name}.")
    db.session.commit()
    return jsonify({"company": company.to_dict()}), 200


@auth_bp.get("/companies")
@role_required("super_admin", "tender_authority", "technical_evaluator", "financial_evaluator")
def list_companies():
    companies = Company.query.order_by(Company.created_at.desc()).all()
    return jsonify({"companies": [c.to_dict() for c in companies]}), 200


@auth_bp.get("/users")
@role_required("super_admin")
def list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@auth_bp.post("/users")
@role_required("super_admin")
def create_user():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    role = (data.get("role") or "bidder").strip()

    if role not in ROLES:
        return jsonify({"error": f"Invalid role. Allowed: {', '.join(ROLES)}"}), 400
    if not name or not email or len(password) < 8:
        return jsonify({"error": "name, email, and password (min 8 chars) are required."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already exists."}), 409

    user = User(
        name=name,
        email=email,
        phone=(data.get("phone") or "").strip() or None,
        role=role,
        is_active=bool(data.get("is_active", True)),
        email_verified=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if role == "bidder":
        db.session.add(
            Company(
                user_id=user.id,
                company_name=(data.get("company_name") or f"{name} Corp").strip(),
                registration_id=(data.get("registration_id") or f"REG-{user.id:05d}").strip(),
                contact_email=email,
            )
        )

    record_audit("CREATE_USER", "user", user.id, f"Admin created user {email} with role {role}.")
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 201


@auth_bp.put("/users/<int:user_id>")
@role_required("super_admin")
def update_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and (data["name"] or "").strip():
        user.name = data["name"].strip()
    if "phone" in data:
        user.phone = (data["phone"] or "").strip() or None
    if "role" in data:
        role = (data["role"] or "").strip()
        if role not in ROLES:
            return jsonify({"error": f"Invalid role. Allowed: {', '.join(ROLES)}"}), 400
        user.role = role
    if "is_active" in data:
        if user.id == g.current_user.id and not bool(data["is_active"]):
            return jsonify({"error": "You cannot deactivate your own active admin account."}), 400
        user.is_active = bool(data["is_active"])
    if data.get("password"):
        if len(data["password"]) < 8:
            return jsonify({"error": "Password must be at least 8 characters."}), 400
        user.set_password(data["password"])
        user.session_version = (user.session_version or 1) + 1

    record_audit("UPDATE_USER", "user", user.id, f"Admin updated user {user.email} (role={user.role}, active={user.is_active}).")
    db.session.commit()
    return jsonify({"user": user.to_dict()}), 200


@auth_bp.get("/roles")
@role_required("super_admin")
def list_roles_and_permissions():
    roles = Role.query.order_by(Role.id.asc()).all()
    perms = Permission.query.order_by(Permission.module.asc(), Permission.code.asc()).all()
    return jsonify({
        "roles": [r.to_dict() for r in roles],
        "permissions": [p.to_dict() for p in perms],
    }), 200


@auth_bp.put("/roles/<int:role_id>/permissions")
@role_required("super_admin")
def update_role_permissions(role_id: int):
    role = db.session.get(Role, role_id)
    if not role:
        return jsonify({"error": "Role not found."}), 404

    data = request.get_json(silent=True) or {}
    perm_codes = data.get("permissions") or []
    perms = Permission.query.filter(Permission.code.in_(perm_codes)).all()

    RolePermission.query.filter_by(role_id=role.id).delete()
    for p in perms:
        db.session.add(RolePermission(role_id=role.id, permission_id=p.id))

    record_audit("UPDATE_ROLE_PERMISSIONS", "role", role.id, f"Updated permissions for {role.name}.")
    db.session.commit()
    return jsonify({"role": role.to_dict()}), 200


@auth_bp.get("/departments")
def list_departments():
    items = Department.query.order_by(Department.name.asc()).all()
    return jsonify({"departments": [d.to_dict() for d in items]}), 200


@auth_bp.post("/departments")
@role_required("super_admin", "tender_authority")
def create_department():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    if not name or not code:
        return jsonify({"error": "name and code are required."}), 400
    if Department.query.filter((Department.name == name) | (Department.code == code)).first():
        return jsonify({"error": "Department with that name or code already exists."}), 409

    dept = Department(
        name=name,
        code=code,
        ministry_or_org=(data.get("ministry_or_org") or "").strip() or None,
        state=(data.get("state") or "").strip() or None,
        is_active=True,
    )
    db.session.add(dept)
    db.session.flush()
    record_audit("CREATE_DEPARTMENT", "department", dept.id, f"Created department {name} ({code}).")
    db.session.commit()
    return jsonify({"department": dept.to_dict()}), 201


@auth_bp.get("/categories")
def list_categories():
    items = Category.query.order_by(Category.name.asc()).all()
    return jsonify({"categories": [c.to_dict() for c in items]}), 200


@auth_bp.post("/categories")
@role_required("super_admin", "tender_authority")
def create_category():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    code = (data.get("code") or "").strip().upper()
    if not name or not code:
        return jsonify({"error": "name and code are required."}), 400
    if Category.query.filter((Category.name == name) | (Category.code == code)).first():
        return jsonify({"error": "Category with that name or code already exists."}), 409

    cat = Category(
        name=name,
        code=code,
        description=(data.get("description") or "").strip() or None,
        is_active=True,
    )
    db.session.add(cat)
    db.session.flush()
    record_audit("CREATE_CATEGORY", "category", cat.id, f"Created category {name} ({code}).")
    db.session.commit()
    return jsonify({"category": cat.to_dict()}), 201


@auth_bp.get("/complaints")
@login_required
def list_complaints():
    query = Complaint.query
    if g.current_user.role not in ("super_admin", "tender_authority"):
        query = query.filter_by(user_id=g.current_user.id)
    items = query.order_by(Complaint.created_at.desc()).all()
    return jsonify({"complaints": [c.to_dict() for c in items]}), 200


@auth_bp.post("/complaints")
@login_required
def create_complaint():
    data = request.get_json(silent=True) or {}
    subject = (data.get("subject") or "").strip()
    description = (data.get("description") or "").strip()
    if not subject or not description:
        return jsonify({"error": "subject and description are required."}), 400

    complaint = Complaint(
        user_id=g.current_user.id,
        tender_id=data.get("tender_id") or None,
        subject=subject,
        category=(data.get("category") or "Procurement Process").strip(),
        description=description,
        status="Open",
    )
    db.session.add(complaint)
    db.session.flush()
    record_audit("CREATE_COMPLAINT", "complaint", complaint.id, f"Filed complaint: {subject}")
    db.session.commit()
    return jsonify({"complaint": complaint.to_dict()}), 201


@auth_bp.put("/complaints/<int:complaint_id>")
@role_required("super_admin", "tender_authority")
def update_complaint(complaint_id: int):
    complaint = db.session.get(Complaint, complaint_id)
    if not complaint:
        return jsonify({"error": "Complaint not found."}), 404
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or complaint.status).strip()
    if status not in COMPLAINT_STATUSES:
        return jsonify({"error": f"Invalid status. Allowed: {', '.join(COMPLAINT_STATUSES)}"}), 400
    complaint.status = status
    if "resolution_notes" in data:
        complaint.resolution_notes = (data.get("resolution_notes") or "").strip() or None
    if status in ("Resolved", "Closed"):
        complaint.resolved_by = g.current_user.id

    create_notification(
        complaint.user_id,
        f"Your complaint '{complaint.subject}' status updated to {status}.",
        notification_type="complaint",
        title="Complaint Update",
    )
    record_audit("UPDATE_COMPLAINT", "complaint", complaint.id, f"Complaint #{complaint.id} marked {status}.")
    db.session.commit()
    return jsonify({"complaint": complaint.to_dict()}), 200


@auth_bp.get("/audit-logs")
@role_required("super_admin", "tender_authority")
def get_audit_logs():
    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=25, type=int)
    action = (request.args.get("action") or "").strip()

    query = AuditLog.query
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    query = query.order_by(AuditLog.created_at.desc())
    result = paginate_query(query, page, per_page)
    return jsonify({
        "audit_logs": [item.to_dict() for item in result["items"]],
        "pagination": {k: v for k, v in result.items() if k != "items"},
    }), 200


@auth_bp.get("/notifications")
@login_required
def list_notifications():
    items = (
        Notification.query.filter_by(user_id=g.current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = Notification.query.filter_by(user_id=g.current_user.id, read_at=None).count()
    return jsonify({
        "notifications": [n.to_dict() for n in items],
        "unread_count": unread_count,
    }), 200


@auth_bp.post("/notifications/<int:notification_id>/read")
@login_required
def mark_notification_read(notification_id: int):
    notif = db.session.get(Notification, notification_id)
    if not notif or notif.user_id != g.current_user.id:
        return jsonify({"error": "Notification not found."}), 404
    if notif.read_at is None:
        notif.read_at = datetime.now(timezone.utc)
        db.session.commit()
    return jsonify({"notification": notif.to_dict()}), 200


@auth_bp.post("/notifications/read-all")
@login_required
def mark_all_notifications_read():
    now = datetime.now(timezone.utc)
    Notification.query.filter_by(user_id=g.current_user.id, read_at=None).update({"read_at": now})
    db.session.commit()
    return jsonify({"message": "All notifications marked as read."}), 200


@auth_bp.post("/notifications/generate-reminders")
@role_required("super_admin", "tender_authority")
def generate_deadline_reminders():
    """Generate deadline reminder notifications for tenders closing within 7 days."""
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(days=7)
    closing = Tender.query.filter(
        Tender.status.in_(("Published", "Amended")),
        Tender.deadline >= now,
        Tender.deadline <= cutoff,
    ).all()
    bidders = User.query.filter_by(role="bidder", is_active=True).all()
    created = 0
    for tender in closing:
        for bidder in bidders:
            create_notification(
                bidder.id,
                f"Reminder: Tender {tender.tender_number} ({tender.title}) closes on {tender.deadline.strftime('%Y-%m-%d %H:%M UTC')}.",
                notification_type="deadline_reminder",
                title="Tender Deadline Reminder",
                tender_id=tender.id,
                to_email=bidder.email,
            )
            created += 1
    record_audit("GENERATE_REMINDERS", "notification", None, f"Generated {created} deadline reminder notifications.")
    db.session.commit()
    return jsonify({"reminders_created": created, "tenders_closing": len(closing)}), 201


@auth_bp.get("/settings")
@role_required("super_admin")
def get_settings():
    items = SystemSetting.query.order_by(SystemSetting.category.asc(), SystemSetting.key.asc()).all()
    return jsonify({"settings": [s.to_dict() for s in items]}), 200


@auth_bp.put("/settings")
@role_required("super_admin")
def update_settings():
    data = request.get_json(silent=True) or {}
    updates = data.get("settings") or []
    if not isinstance(updates, list):
        return jsonify({"error": "settings list is required."}), 400

    for item in updates:
        key = (item.get("key") or "").strip()
        if not key:
            continue
        setting = SystemSetting.query.filter_by(key=key).first()
        if not setting:
            setting = SystemSetting(
                category=(item.get("category") or "general").strip(),
                key=key,
                is_secret=bool(item.get("is_secret", False)),
                description=(item.get("description") or "").strip() or None,
            )
            db.session.add(setting)
        val = item.get("value")
        # Avoid overwriting existing secret with mask placeholder
        if setting.is_secret and val == "***configured***":
            continue
        setting.value = str(val) if val is not None else ""
        setting.updated_by = g.current_user.id

    record_audit("UPDATE_SETTINGS", "system_setting", None, f"Updated {len(updates)} system setting(s).")
    db.session.commit()
    return jsonify({"settings": [s.to_dict() for s in SystemSetting.query.order_by(SystemSetting.category.asc(), SystemSetting.key.asc()).all()]}), 200


@auth_bp.get("/admin/backup")
@role_required("super_admin")
def export_backup():
    """Export an encrypted-ready JSON snapshot of core platform data for backup/recovery."""
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "departments": [d.to_dict() for d in Department.query.all()],
        "categories": [c.to_dict() for c in Category.query.all()],
        "tenders": [t.to_dict(include_relations=True) for t in Tender.query.all()],
        "companies": [c.to_dict() for c in Company.query.all()],
        "settings_keys": [s.key for s in SystemSetting.query.all()],
    }
    record_audit("EXPORT_BACKUP", "system", None, "Super Admin exported platform JSON backup.")
    db.session.commit()
    return Response(
        json.dumps(payload, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=tendersphere_backup.json"},
    )
