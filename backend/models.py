"""SQLAlchemy normalized relational data models for TenderSphere AI."""

from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash
from extensions import db

ROLES = (
    "super_admin",
    "tender_authority",
    "bidder",
    "technical_evaluator",
    "financial_evaluator",
    "public_viewer",
)

TENDER_STATUSES = (
    "Draft",
    "Published",
    "Amended",
    "Closed",
    "Under Evaluation",
    "Awarded",
    "Cancelled",
)

BID_STATUSES = (
    "Draft",
    "Submitted",
    "Under Review",
    "Shortlisted",
    "Rejected",
    "Withdrawn",
    "Awarded",
)

PAYMENT_STATUSES = (
    "Pending",
    "Paid",
    "Verified",
    "Refund Initiated",
    "Refunded",
    "Forfeited",
)

CRM_STATUSES = (
    "New",
    "Contacted",
    "Qualified",
    "Proposal",
    "Converted",
    "Closed",
)

COMPLAINT_STATUSES = ("Open", "In Progress", "Resolved", "Closed")


def utcnow():
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def iso_or_none(dt):
    """Serialize a datetime object to ISO-8601 string if present."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).isoformat()
    return dt.isoformat()


class Role(db.Model):
    """Configurable platform roles."""

    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    is_system = db.Column(db.Boolean, nullable=False, default=True)

    permissions = db.relationship("RolePermission", back_populates="role", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "display_name": self.display_name,
            "description": self.description,
            "is_system": self.is_system,
            "permissions": [rp.permission.code for rp in self.permissions if rp.permission],
        }


class Permission(db.Model):
    """Fine-grained RBAC permissions."""

    __tablename__ = "permissions"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(80), unique=True, nullable=False, index=True)
    module = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "module": self.module,
            "description": self.description,
        }


class RolePermission(db.Model):
    """Association table mapping roles to permissions."""

    __tablename__ = "role_permissions"
    __table_args__ = (db.UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),)

    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False, index=True)
    permission_id = db.Column(db.Integer, db.ForeignKey("permissions.id"), nullable=False, index=True)

    role = db.relationship("Role", back_populates="permissions")
    permission = db.relationship("Permission")


class User(db.Model):
    """Platform user accounts and role assignments."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(40), nullable=False, default="bidder", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    email_verified = db.Column(db.Boolean, nullable=False, default=True)
    session_version = db.Column(db.Integer, nullable=False, default=1)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    company = db.relationship("Company", back_populates="user", uselist=False, cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "is_active": self.is_active,
            "email_verified": self.email_verified,
            "last_login_at": iso_or_none(self.last_login_at),
            "created_at": iso_or_none(self.created_at),
            "company": self.company.to_dict() if self.company else None,
        }


class OTPVerification(db.Model):
    """OTP codes for email verification and password reset."""

    __tablename__ = "otp_verifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    email = db.Column(db.String(180), nullable=False, index=True)
    purpose = db.Column(db.String(40), nullable=False)  # email_verify | password_reset
    otp_code = db.Column(db.String(12), nullable=False)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class Company(db.Model):
    """Bidder company profiles used for submissions, eligibility checks, and CRM."""

    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    company_name = db.Column(db.String(200), nullable=False, index=True)
    registration_id = db.Column(db.String(100), nullable=False)
    gstin = db.Column(db.String(40), nullable=True)
    pan_number = db.Column(db.String(20), nullable=True)
    contact_email = db.Column(db.String(180), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    website = db.Column(db.String(200), nullable=True)
    sector = db.Column(db.String(120), nullable=True)
    state = db.Column(db.String(80), nullable=True, index=True)
    city = db.Column(db.String(80), nullable=True)
    location = db.Column(db.String(120), nullable=True)
    annual_turnover = db.Column(db.Float, nullable=True, default=0.0)
    years_experience = db.Column(db.Integer, nullable=True, default=0)
    certifications = db.Column(db.Text, nullable=True)
    msme_registered = db.Column(db.Boolean, nullable=False, default=False)
    verification_status = db.Column(db.String(40), nullable=False, default="Verified")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="company")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "company_name": self.company_name,
            "registration_id": self.registration_id,
            "gstin": self.gstin,
            "pan_number": self.pan_number,
            "contact_email": self.contact_email,
            "phone": self.phone,
            "website": self.website,
            "sector": self.sector,
            "state": self.state,
            "city": self.city,
            "location": self.location,
            "annual_turnover": self.annual_turnover,
            "years_experience": self.years_experience,
            "certifications": self.certifications,
            "msme_registered": self.msme_registered,
            "verification_status": self.verification_status,
            "created_at": iso_or_none(self.created_at),
        }


class Department(db.Model):
    """Government/enterprise procurement departments."""

    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False, index=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    ministry_or_org = db.Column(db.String(180), nullable=True)
    state = db.Column(db.String(80), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "ministry_or_org": self.ministry_or_org,
            "state": self.state,
            "is_active": self.is_active,
            "created_at": iso_or_none(self.created_at),
        }


class Category(db.Model):
    """Procurement tender categories."""

    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description,
            "is_active": self.is_active,
            "created_at": iso_or_none(self.created_at),
        }


class Tender(db.Model):
    """Master tender notice records."""

    __tablename__ = "tenders"

    id = db.Column(db.Integer, primary_key=True)
    tender_number = db.Column(db.String(80), unique=True, nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=True, index=True)
    department = db.Column(db.String(150), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=True, index=True)
    category = db.Column(db.String(120), nullable=False, index=True)
    state = db.Column(db.String(80), nullable=True, index=True)
    city = db.Column(db.String(80), nullable=True, index=True)
    location = db.Column(db.String(120), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    eligibility_criteria = db.Column(db.Text, nullable=True)
    min_turnover = db.Column(db.Float, nullable=True, default=0.0)
    min_experience_years = db.Column(db.Integer, nullable=True, default=0)
    required_certifications = db.Column(db.Text, nullable=True)
    estimated_value = db.Column(db.Float, nullable=False, default=0.0)
    emd_amount = db.Column(db.Float, nullable=False, default=0.0)
    tender_fee = db.Column(db.Float, nullable=False, default=0.0)
    publication_date = db.Column(db.DateTime(timezone=True), nullable=True)
    deadline = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    status = db.Column(db.String(40), nullable=False, default="Draft", index=True)
    is_public = db.Column(db.Boolean, nullable=False, default=True)
    cancellation_reason = db.Column(db.Text, nullable=True)
    assigned_evaluator_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    author = db.relationship("User", foreign_keys=[created_by])
    assigned_evaluator = db.relationship("User", foreign_keys=[assigned_evaluator_id])
    department_rel = db.relationship("Department", foreign_keys=[department_id])
    category_rel = db.relationship("Category", foreign_keys=[category_id])
    corrigendums = db.relationship(
        "Corrigendum",
        back_populates="tender",
        order_by="Corrigendum.publication_date.asc(), Corrigendum.id.asc()",
        cascade="all, delete-orphan",
    )
    amendment_history = db.relationship(
        "AmendmentHistory",
        back_populates="tender",
        order_by="AmendmentHistory.changed_at.desc()",
        cascade="all, delete-orphan",
    )
    bids = db.relationship("Bid", back_populates="tender", cascade="all, delete-orphan")
    contract = db.relationship("Contract", back_populates="tender", uselist=False, cascade="all, delete-orphan")

    def to_dict(self, include_relations: bool = False):
        data = {
            "id": self.id,
            "tender_number": self.tender_number,
            "title": self.title,
            "department_id": self.department_id,
            "department": self.department,
            "category_id": self.category_id,
            "category": self.category,
            "state": self.state,
            "city": self.city,
            "location": self.location,
            "description": self.description,
            "eligibility_criteria": self.eligibility_criteria,
            "min_turnover": self.min_turnover,
            "min_experience_years": self.min_experience_years,
            "required_certifications": self.required_certifications,
            "estimated_value": self.estimated_value,
            "emd_amount": self.emd_amount,
            "tender_fee": self.tender_fee,
            "publication_date": iso_or_none(self.publication_date),
            "deadline": iso_or_none(self.deadline),
            "status": self.status,
            "is_public": self.is_public,
            "cancellation_reason": self.cancellation_reason,
            "assigned_evaluator_id": self.assigned_evaluator_id,
            "assigned_evaluator_name": self.assigned_evaluator.name if self.assigned_evaluator else None,
            "created_by": self.created_by,
            "author_name": self.author.name if self.author else None,
            "corrigendum_count": len(self.corrigendums),
            "bid_count": len(self.bids),
            "created_at": iso_or_none(self.created_at),
            "updated_at": iso_or_none(self.updated_at),
        }
        if include_relations:
            data["corrigendums"] = [c.to_dict() for c in self.corrigendums]
            data["amendment_history"] = [a.to_dict() for a in self.amendment_history]
            data["contract"] = self.contract.to_dict() if self.contract else None
        return data


class FavouriteTender(db.Model):
    """Saved favourite tenders per user."""

    __tablename__ = "favourite_tenders"
    __table_args__ = (db.UniqueConstraint("user_id", "tender_id", name="uq_user_fav_tender"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class Corrigendum(db.Model):
    """Official amendments and corrections linked to a tender."""

    __tablename__ = "corrigendums"

    id = db.Column(db.Integer, primary_key=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=False, index=True)
    corrigendum_number = db.Column(db.String(80), nullable=False)
    publication_date = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    description = db.Column(db.Text, nullable=False)
    revised_deadline = db.Column(db.DateTime(timezone=True), nullable=True)
    revised_estimated_value = db.Column(db.Float, nullable=True)
    revised_emd_amount = db.Column(db.Float, nullable=True)
    revised_tender_fee = db.Column(db.Float, nullable=True)
    revised_fields_json = db.Column(db.Text, nullable=True)
    attachment_name = db.Column(db.String(255), nullable=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    tender = db.relationship("Tender", back_populates="corrigendums")
    author = db.relationship("User", foreign_keys=[created_by])

    def to_dict(self):
        return {
            "id": self.id,
            "tender_id": self.tender_id,
            "corrigendum_number": self.corrigendum_number,
            "publication_date": iso_or_none(self.publication_date),
            "description": self.description,
            "revised_deadline": iso_or_none(self.revised_deadline),
            "revised_estimated_value": self.revised_estimated_value,
            "revised_emd_amount": self.revised_emd_amount,
            "revised_tender_fee": self.revised_tender_fee,
            "revised_fields_json": self.revised_fields_json,
            "attachment_name": self.attachment_name,
            "document_id": self.document_id,
            "created_by": self.created_by,
            "author_name": self.author.name if self.author else None,
            "created_at": iso_or_none(self.created_at),
        }


class AmendmentHistory(db.Model):
    """Normalized old vs. new field comparison history for tender amendments."""

    __tablename__ = "amendment_history"

    id = db.Column(db.Integer, primary_key=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=False, index=True)
    corrigendum_id = db.Column(db.Integer, db.ForeignKey("corrigendums.id"), nullable=True, index=True)
    field_name = db.Column(db.String(80), nullable=False)
    old_value = db.Column(db.Text, nullable=True)
    new_value = db.Column(db.Text, nullable=True)
    changed_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    changed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    tender = db.relationship("Tender", back_populates="amendment_history")
    actor = db.relationship("User", foreign_keys=[changed_by])

    def to_dict(self):
        return {
            "id": self.id,
            "tender_id": self.tender_id,
            "corrigendum_id": self.corrigendum_id,
            "field_name": self.field_name,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "changed_by": self.changed_by,
            "changed_by_name": self.actor.name if self.actor else None,
            "changed_at": iso_or_none(self.changed_at),
        }


class Document(db.Model):
    """Document vault metadata, permissions, expiry tracking, and extracted text."""

    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    owner_type = db.Column(db.String(50), nullable=False, index=True)  # tender | company | bid | corrigendum
    owner_id = db.Column(db.Integer, nullable=False, index=True)
    document_category = db.Column(db.String(60), nullable=False, default="tender_document")
    file_name = db.Column(db.String(255), nullable=False)
    storage_key = db.Column(db.String(255), nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    mime_type = db.Column(db.String(120), nullable=True)
    file_size = db.Column(db.Integer, nullable=True)
    is_public = db.Column(db.Boolean, nullable=False, default=True)
    expiry_date = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    extracted_text = db.Column(db.Text, nullable=True)
    uploaded_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    uploader = db.relationship("User", foreign_keys=[uploaded_by])

    def to_dict(self, include_text: bool = False):
        data = {
            "id": self.id,
            "owner_type": self.owner_type,
            "owner_id": self.owner_id,
            "document_category": self.document_category,
            "file_name": self.file_name,
            "storage_key": self.storage_key,
            "version": self.version,
            "mime_type": self.mime_type,
            "file_size": self.file_size,
            "is_public": self.is_public,
            "expiry_date": iso_or_none(self.expiry_date),
            "has_extracted_text": bool(self.extracted_text),
            "uploaded_by": self.uploaded_by,
            "uploader_name": self.uploader.name if self.uploader else None,
            "created_at": iso_or_none(self.created_at),
        }
        if include_text:
            data["extracted_text"] = self.extracted_text
        return data


class DocumentAnalysis(db.Model):
    """AI Document Intelligence extraction and processing history."""

    __tablename__ = "document_analyses"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=True, index=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=True, index=True)
    file_name = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text, nullable=False)
    eligibility_conditions = db.Column(db.Text, nullable=True)
    emd_extracted = db.Column(db.String(120), nullable=True)
    tender_fee_extracted = db.Column(db.String(120), nullable=True)
    deadline_extracted = db.Column(db.String(120), nullable=True)
    required_certificates = db.Column(db.Text, nullable=True)
    important_clauses = db.Column(db.Text, nullable=True)
    missing_info = db.Column(db.Text, nullable=True)
    analyzed_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    analyzer = db.relationship("User", foreign_keys=[analyzed_by])

    def to_dict(self):
        return {
            "id": self.id,
            "document_id": self.document_id,
            "tender_id": self.tender_id,
            "file_name": self.file_name,
            "extracted_text": self.extracted_text,
            "summary": self.summary,
            "eligibility_conditions": self.eligibility_conditions,
            "emd_extracted": self.emd_extracted,
            "tender_fee_extracted": self.tender_fee_extracted,
            "deadline_extracted": self.deadline_extracted,
            "required_certificates": self.required_certificates,
            "important_clauses": self.important_clauses,
            "missing_info": self.missing_info,
            "analyzed_by": self.analyzed_by,
            "analyzer_name": self.analyzer.name if self.analyzer else None,
            "created_at": iso_or_none(self.created_at),
        }


class Bid(db.Model):
    """Bidder submissions against a tender."""

    __tablename__ = "bids"

    id = db.Column(db.Integer, primary_key=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=False, index=True)
    bidder_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=True)
    bid_reference = db.Column(db.String(80), unique=True, nullable=False)
    bid_amount = db.Column(db.Float, nullable=False)
    technical_proposal = db.Column(db.Text, nullable=False)
    emd_reference = db.Column(db.String(120), nullable=True)
    tender_fee_reference = db.Column(db.String(120), nullable=True)
    compliance_notes = db.Column(db.Text, nullable=True)
    withdrawal_reason = db.Column(db.Text, nullable=True)
    withdrawn_at = db.Column(db.DateTime(timezone=True), nullable=True)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    status = db.Column(db.String(40), nullable=False, default="Submitted", index=True)

    tender = db.relationship("Tender", back_populates="bids")
    bidder = db.relationship("User", foreign_keys=[bidder_id])
    company = db.relationship("Company", foreign_keys=[company_id])
    evaluations = db.relationship("Evaluation", back_populates="bid", cascade="all, delete-orphan")

    def to_dict(self, include_evaluations: bool = False, hide_financial: bool = False):
        data = {
            "id": self.id,
            "tender_id": self.tender_id,
            "tender_number": self.tender.tender_number if self.tender else None,
            "tender_title": self.tender.title if self.tender else None,
            "bidder_id": self.bidder_id,
            "bidder_name": self.bidder.name if self.bidder else None,
            "company_id": self.company_id,
            "company_name": self.company.company_name if self.company else (self.bidder.name if self.bidder else None),
            "bid_reference": self.bid_reference,
            "bid_amount": None if hide_financial else self.bid_amount,
            "financial_sealed": hide_financial,
            "technical_proposal": self.technical_proposal,
            "emd_reference": self.emd_reference,
            "tender_fee_reference": self.tender_fee_reference,
            "compliance_notes": self.compliance_notes,
            "withdrawal_reason": self.withdrawal_reason,
            "withdrawn_at": iso_or_none(self.withdrawn_at),
            "submitted_at": iso_or_none(self.submitted_at),
            "status": self.status,
            "evaluation_count": len(self.evaluations),
        }
        if include_evaluations:
            data["evaluations"] = [e.to_dict() for e in self.evaluations]
        return data


class Evaluation(db.Model):
    """Technical and financial evaluation records for submitted bids."""

    __tablename__ = "evaluations"

    id = db.Column(db.Integer, primary_key=True)
    bid_id = db.Column(db.Integer, db.ForeignKey("bids.id"), nullable=False, index=True)
    evaluator_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    evaluation_type = db.Column(db.String(30), nullable=False)  # technical | financial
    eligibility_verified = db.Column(db.Boolean, nullable=False, default=True)
    documents_verified = db.Column(db.Boolean, nullable=False, default=True)
    score = db.Column(db.Float, nullable=False)
    rank_order = db.Column(db.Integer, nullable=True)
    remarks = db.Column(db.Text, nullable=False)
    recommendation = db.Column(db.String(50), nullable=False, default="Qualified")
    approval_status = db.Column(db.String(40), nullable=False, default="Pending")  # Pending | Approved | Rejected
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    approved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    bid = db.relationship("Bid", back_populates="evaluations")
    evaluator = db.relationship("User", foreign_keys=[evaluator_id])
    approver = db.relationship("User", foreign_keys=[approved_by])

    def to_dict(self):
        return {
            "id": self.id,
            "bid_id": self.bid_id,
            "evaluator_id": self.evaluator_id,
            "evaluator_name": self.evaluator.name if self.evaluator else None,
            "evaluation_type": self.evaluation_type,
            "eligibility_verified": self.eligibility_verified,
            "documents_verified": self.documents_verified,
            "score": self.score,
            "rank_order": self.rank_order,
            "remarks": self.remarks,
            "recommendation": self.recommendation,
            "approval_status": self.approval_status,
            "approved_by": self.approved_by,
            "approver_name": self.approver.name if self.approver else None,
            "approved_at": iso_or_none(self.approved_at),
            "created_at": iso_or_none(self.created_at),
        }


class EMDPayment(db.Model):
    """EMD and tender fee payment tracking and refund lifecycle."""

    __tablename__ = "emd_payments"

    id = db.Column(db.Integer, primary_key=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=False, index=True)
    bid_id = db.Column(db.Integer, db.ForeignKey("bids.id"), nullable=True, index=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    payment_type = db.Column(db.String(30), nullable=False, default="EMD")  # EMD | Tender Fee
    amount = db.Column(db.Float, nullable=False)
    payment_mode = db.Column(db.String(50), nullable=False, default="Online Gateway")
    gateway_provider = db.Column(db.String(40), nullable=True)
    payment_reference = db.Column(db.String(120), unique=True, nullable=False)
    status = db.Column(db.String(40), nullable=False, default="Paid", index=True)
    refund_reference = db.Column(db.String(120), nullable=True)
    refunded_at = db.Column(db.DateTime(timezone=True), nullable=True)
    remarks = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    tender = db.relationship("Tender")
    company = db.relationship("Company")
    user = db.relationship("User")
    transactions = db.relationship("Transaction", back_populates="payment", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "tender_id": self.tender_id,
            "tender_number": self.tender.tender_number if self.tender else None,
            "tender_title": self.tender.title if self.tender else None,
            "bid_id": self.bid_id,
            "company_id": self.company_id,
            "company_name": self.company.company_name if self.company else (self.user.name if self.user else None),
            "user_id": self.user_id,
            "payment_type": self.payment_type,
            "amount": self.amount,
            "payment_mode": self.payment_mode,
            "gateway_provider": self.gateway_provider,
            "payment_reference": self.payment_reference,
            "status": self.status,
            "refund_reference": self.refund_reference,
            "refunded_at": iso_or_none(self.refunded_at),
            "remarks": self.remarks,
            "created_at": iso_or_none(self.created_at),
        }


class Transaction(db.Model):
    """Immutable financial ledger transactions."""

    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    emd_payment_id = db.Column(db.Integer, db.ForeignKey("emd_payments.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    transaction_ref = db.Column(db.String(120), unique=True, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="INR")
    tx_type = db.Column(db.String(30), nullable=False)  # Debit | Refund | Exemption
    status = db.Column(db.String(30), nullable=False, default="Success")
    gateway_payload = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    payment = db.relationship("EMDPayment", back_populates="transactions")

    def to_dict(self):
        return {
            "id": self.id,
            "emd_payment_id": self.emd_payment_id,
            "user_id": self.user_id,
            "transaction_ref": self.transaction_ref,
            "amount": self.amount,
            "currency": self.currency,
            "tx_type": self.tx_type,
            "status": self.status,
            "created_at": iso_or_none(self.created_at),
        }


class CRMLead(db.Model):
    """Company enquiries, leads, and bidder onboarding CRM records."""

    __tablename__ = "crm_leads"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=True)
    company_name = db.Column(db.String(200), nullable=False)
    contact_person = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    state = db.Column(db.String(80), nullable=True)
    city = db.Column(db.String(80), nullable=True)
    enquiry_subject = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(40), nullable=False, default="New", index=True)
    assigned_to = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    next_follow_up = db.Column(db.DateTime(timezone=True), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    owner = db.relationship("User", foreign_keys=[assigned_to])
    communications = db.relationship(
        "CRMCommunication",
        back_populates="lead",
        order_by="CRMCommunication.created_at.desc()",
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_comms: bool = False):
        data = {
            "id": self.id,
            "company_id": self.company_id,
            "company_name": self.company_name,
            "contact_person": self.contact_person,
            "email": self.email,
            "phone": self.phone,
            "state": self.state,
            "city": self.city,
            "enquiry_subject": self.enquiry_subject,
            "status": self.status,
            "assigned_to": self.assigned_to,
            "assigned_to_name": self.owner.name if self.owner else None,
            "next_follow_up": iso_or_none(self.next_follow_up),
            "notes": self.notes,
            "communication_count": len(self.communications),
            "created_at": iso_or_none(self.created_at),
            "updated_at": iso_or_none(self.updated_at),
        }
        if include_comms:
            data["communications"] = [c.to_dict() for c in self.communications]
        return data


class CRMCommunication(db.Model):
    """Customer communication history entries on CRM leads."""

    __tablename__ = "crm_communications"

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(db.Integer, db.ForeignKey("crm_leads.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    channel = db.Column(db.String(30), nullable=False, default="Email")  # Email | Phone | Meeting | Portal
    summary = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    lead = db.relationship("CRMLead", back_populates="communications")
    actor = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self):
        return {
            "id": self.id,
            "lead_id": self.lead_id,
            "user_id": self.user_id,
            "user_name": self.actor.name if self.actor else None,
            "channel": self.channel,
            "summary": self.summary,
            "created_at": iso_or_none(self.created_at),
        }


class Complaint(db.Model):
    """Grievances and complaints managed by Super Admin / Tender Authority."""

    __tablename__ = "complaints"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=True)
    subject = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Procurement Process")
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(40), nullable=False, default="Open", index=True)
    resolution_notes = db.Column(db.Text, nullable=True)
    resolved_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    reporter = db.relationship("User", foreign_keys=[user_id])
    tender = db.relationship("Tender", foreign_keys=[tender_id])

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "reporter_name": self.reporter.name if self.reporter else None,
            "tender_id": self.tender_id,
            "tender_number": self.tender.tender_number if self.tender else None,
            "subject": self.subject,
            "category": self.category,
            "description": self.description,
            "status": self.status,
            "resolution_notes": self.resolution_notes,
            "resolved_by": self.resolved_by,
            "created_at": iso_or_none(self.created_at),
            "updated_at": iso_or_none(self.updated_at),
        }


class Notification(db.Model):
    """User notifications for deadlines, corrigendums, and bid updates."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), nullable=True)
    title = db.Column(db.String(180), nullable=True)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), nullable=False, default="info")
    email_sent = db.Column(db.Boolean, nullable=False, default=False)
    read_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="notifications")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "tender_id": self.tender_id,
            "title": self.title,
            "message": self.message,
            "notification_type": self.notification_type,
            "email_sent": self.email_sent,
            "read_at": iso_or_none(self.read_at),
            "created_at": iso_or_none(self.created_at),
        }


class AuditLog(db.Model):
    """Traceable activity log for security and compliance."""

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    action = db.Column(db.String(100), nullable=False, index=True)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "user_name": self.user.name if self.user else "System",
            "user_email": self.user.email if self.user else None,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": self.details,
            "ip_address": self.ip_address,
            "created_at": iso_or_none(self.created_at),
        }


class Contract(db.Model):
    """Post-award contract reference records."""

    __tablename__ = "contracts"

    id = db.Column(db.Integer, primary_key=True)
    tender_id = db.Column(db.Integer, db.ForeignKey("tenders.id"), unique=True, nullable=False)
    awarded_bid_id = db.Column(db.Integer, db.ForeignKey("bids.id"), nullable=False)
    contract_reference = db.Column(db.String(100), unique=True, nullable=False)
    start_date = db.Column(db.DateTime(timezone=True), nullable=True)
    end_date = db.Column(db.DateTime(timezone=True), nullable=True)
    status = db.Column(db.String(40), nullable=False, default="Active")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    tender = db.relationship("Tender", back_populates="contract")
    awarded_bid = db.relationship("Bid", foreign_keys=[awarded_bid_id])

    def to_dict(self):
        return {
            "id": self.id,
            "tender_id": self.tender_id,
            "awarded_bid_id": self.awarded_bid_id,
            "contract_reference": self.contract_reference,
            "start_date": iso_or_none(self.start_date),
            "end_date": iso_or_none(self.end_date),
            "status": self.status,
            "created_at": iso_or_none(self.created_at),
        }


class SystemSetting(db.Model):
    """System-wide configurable settings (general, email, AI, payment, backup)."""

    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=True)
    is_secret = db.Column(db.Boolean, nullable=False, default=False)
    description = db.Column(db.String(255), nullable=True)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    def to_dict(self):
        masked = "***configured***" if (self.is_secret and self.value) else ("" if self.is_secret else self.value)
        return {
            "id": self.id,
            "category": self.category,
            "key": self.key,
            "value": masked,
            "is_secret": self.is_secret,
            "has_value": bool(self.value),
            "description": self.description,
            "updated_at": iso_or_none(self.updated_at),
        }
