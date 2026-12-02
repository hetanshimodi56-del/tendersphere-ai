"""Comprehensive automated API, RBAC, AI, finance, CRM, and export tests for TenderSphere AI."""

from datetime import datetime, timedelta, timezone
import io
import pytest
from app import create_app
from config import TestConfig
from extensions import db
from models import Category, Company, Department, User


@pytest.fixture()
def client():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()

        admin = User(name="Admin", email="admin@test.local", role="super_admin")
        admin.set_password("Admin@12345")
        authority = User(name="Authority", email="authority@test.local", role="tender_authority")
        authority.set_password("Authority@123")
        bidder = User(name="Bidder", email="bidder@test.local", role="bidder")
        bidder.set_password("Bidder@12345")
        tech_eval = User(name="Tech Eval", email="tech@test.local", role="technical_evaluator")
        tech_eval.set_password("Eval@12345")
        viewer = User(name="Public Viewer", email="viewer@test.local", role="public_viewer")
        viewer.set_password("Viewer@12345")

        db.session.add_all([admin, authority, bidder, tech_eval, viewer])
        db.session.add(Department(name="IT Dept", code="ITD", state="Maharashtra"))
        db.session.add(Category(name="IT & Cloud", code="ITC"))
        db.session.flush()

        db.session.add(
            Company(
                user_id=bidder.id,
                company_name="Horizon Cloud Pvt Ltd",
                registration_id="REG-1001",
                gstin="27AABCH1234F1Z5",
                contact_email="bidder@test.local",
                sector="IT & Cloud",
                state="Maharashtra",
                city="Mumbai",
                location="Mumbai, Maharashtra",
                annual_turnover=80000000.0,
                years_experience=6,
                certifications="ISO 27001, ISO 9001",
            )
        )
        db.session.commit()

    with app.test_client() as test_client:
        yield test_client


def _login(client, email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200
    return resp.get_json()["access_token"]


def test_health_and_public_portal(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"

    pub = client.get("/api/public/tenders")
    assert pub.status_code == 200
    assert "tenders" in pub.get_json()


def test_auth_otp_reset_and_rbac(client):
    # Bad login fails
    assert client.post("/api/auth/login", json={"email": "admin@test.local", "password": "wrong"}).status_code == 401

    # Self registration + OTP email verification
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "New Bidder",
            "email": "newbidder@test.local",
            "password": "Password@123",
            "company_name": "NewCo Infra",
            "registration_id": "REG-999",
        },
    )
    assert reg.status_code == 201
    otp_code = reg.get_json()["verification_otp_preview"]
    ver = client.post("/api/auth/verify-otp", json={"email": "newbidder@test.local", "otp_code": otp_code})
    assert ver.status_code == 200
    assert ver.get_json()["user"]["email_verified"] is True

    # Forgot + reset password invalidates old session_version
    forgot = client.post("/api/auth/forgot-password", json={"email": "newbidder@test.local"})
    reset_otp = forgot.get_json()["otp_preview"]
    reset = client.post(
        "/api/auth/reset-password",
        json={"email": "newbidder@test.local", "otp_code": reset_otp, "new_password": "NewPassword@123"},
    )
    assert reset.status_code == 200
    assert client.post("/api/auth/login", json={"email": "newbidder@test.local", "password": "NewPassword@123"}).status_code == 200

    # RBAC checks
    bidder_token = _login(client, "bidder@test.local", "Bidder@12345")
    viewer_token = _login(client, "viewer@test.local", "Viewer@12345")
    assert client.get("/api/users", headers={"Authorization": f"Bearer {bidder_token}"}).status_code == 403
    assert client.get("/api/bids", headers={"Authorization": f"Bearer {viewer_token}"}).status_code == 403


def test_full_tender_corrigendum_bid_finance_evaluation_crm_and_reports(client):
    admin_headers = {"Authorization": f"Bearer {_login(client, 'admin@test.local', 'Admin@12345')}"}
    auth_headers = {"Authorization": f"Bearer {_login(client, 'authority@test.local', 'Authority@123')}"}
    bidder_headers = {"Authorization": f"Bearer {_login(client, 'bidder@test.local', 'Bidder@12345')}"}
    eval_headers = {"Authorization": f"Bearer {_login(client, 'tech@test.local', 'Eval@12345')}"}

    deadline = (datetime.now(timezone.utc) + timedelta(days=15)).isoformat()

    # 1. Create & Publish tender
    create_resp = client.post(
        "/api/tenders",
        headers=auth_headers,
        json={
            "tender_number": "TS-2026-999",
            "title": "Cloud Security Gateway Upgrade",
            "department": "IT Dept",
            "category": "IT & Cloud",
            "state": "Maharashtra",
            "city": "Mumbai",
            "location": "Mumbai, Maharashtra",
            "description": "Upgrade perimeter firewalls and cloud SOC telemetry.",
            "min_turnover": 50000000,
            "min_experience_years": 4,
            "required_certifications": "ISO 27001",
            "estimated_value": 15000000,
            "emd_amount": 300000,
            "tender_fee": 5000,
            "deadline": deadline,
            "status": "Published",
        },
    )
    assert create_resp.status_code == 201
    tender_id = create_resp.get_json()["tender"]["id"]

    # 2. Favourite tender + filter search by state
    fav = client.post(f"/api/tenders/{tender_id}/favourite", headers=bidder_headers)
    assert fav.status_code == 200 and fav.get_json()["is_favourite"] is True
    search = client.get("/api/tenders?state=Maharashtra&favourites_only=true", headers=bidder_headers)
    assert search.status_code == 200 and len(search.get_json()["tenders"]) == 1

    # 3. Corrigendum + AmendmentHistory diff
    corr_resp = client.post(
        f"/api/tenders/{tender_id}/corrigendums",
        headers=auth_headers,
        json={
            "corrigendum_number": "CORR-999-1",
            "description": "Extended submission deadline by 5 days.",
            "revised_deadline": (datetime.now(timezone.utc) + timedelta(days=20)).isoformat(),
        },
    )
    assert corr_resp.status_code == 201
    assert corr_resp.get_json()["tender"]["status"] == "Amended"
    assert len(corr_resp.get_json()["tender"]["amendment_history"]) >= 1

    # 4. EMD Payment & Ledger Transaction
    pay_resp = client.post(
        "/api/finance/payments",
        headers=bidder_headers,
        json={"tender_id": tender_id, "payment_type": "EMD", "amount": 300000, "payment_mode": "Online Gateway"},
    )
    assert pay_resp.status_code == 201
    payment_id = pay_resp.get_json()["payment"]["id"]
    assert client.post(f"/api/finance/payments/{payment_id}/verify", headers=auth_headers).status_code == 200

    # 5. Bid submission & Technical confidentiality check (bid_amount sealed from tech evaluator while Amended)
    bid_resp = client.post(
        f"/api/tenders/{tender_id}/bids",
        headers=bidder_headers,
        json={
            "bid_amount": 14250000,
            "technical_proposal": "Full HA deployment with ISO 27001 certified SOC.",
            "emd_reference": pay_resp.get_json()["payment"]["payment_reference"],
        },
    )
    assert bid_resp.status_code == 201
    bid_id = bid_resp.get_json()["bid"]["id"]

    sealed_view = client.get(f"/api/tenders/{tender_id}/bids", headers=eval_headers)
    assert sealed_view.status_code == 200
    assert sealed_view.get_json()["bids"][0]["financial_sealed"] is True
    assert sealed_view.get_json()["bids"][0]["bid_amount"] is None

    # 6. Technical Evaluation + Approval + Award
    ev_resp = client.post(
        f"/api/bids/{bid_id}/evaluations",
        headers=eval_headers,
        json={"score": 91, "remarks": "Compliant technical proposal.", "recommendation": "Qualified"},
    )
    assert ev_resp.status_code == 201
    eval_id = ev_resp.get_json()["evaluation"]["id"]
    assert client.post(f"/api/evaluations/{eval_id}/approve", headers=auth_headers, json={"approval_status": "Approved"}).status_code == 200

    award_resp = client.post(f"/api/tenders/{tender_id}/award", headers=auth_headers, json={"bid_id": bid_id})
    assert award_resp.status_code == 201
    assert award_resp.get_json()["tender"]["status"] == "Awarded"

    # 7. AI Document Intelligence (upload TXT & analyze + compare)
    a1 = client.post(
        "/api/doc-intelligence/analyze",
        headers=auth_headers,
        json={
            "file_name": "RFP_v1.txt",
            "text": "Tender TS-2026-999. EMD: INR 300000. Tender Fee: INR 5000. ISO 27001 required.",
            "tender_id": tender_id,
        },
    )
    a2 = client.post(
        "/api/doc-intelligence/analyze",
        headers=auth_headers,
        json={
            "file_name": "RFP_v2.txt",
            "text": "Tender TS-2026-999. EMD: INR 350000. Tender Fee: INR 5000. ISO 27001 and ISO 9001 required.",
            "tender_id": tender_id,
        },
    )
    assert a1.status_code == 201 and a2.status_code == 201
    cmp_resp = client.post(
        "/api/doc-intelligence/compare",
        headers=auth_headers,
        json={"analysis_id_a": a1.get_json()["analysis"]["id"], "analysis_id_b": a2.get_json()["analysis"]["id"]},
    )
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.get_json()["comparison"]["field_differences"]) >= 1

    # 8. CRM Lead + Communication
    lead = client.post(
        "/api/crm/leads",
        headers=auth_headers,
        json={
            "company_name": "InfraWorks India",
            "contact_person": "Ritu Verma",
            "email": "ritu@infraworks.in",
            "enquiry_subject": "Portal onboarding help",
        },
    )
    assert lead.status_code == 201
    lead_id = lead.get_json()["lead"]["id"]
    assert client.post(
        f"/api/crm/leads/{lead_id}/communications",
        headers=auth_headers,
        json={"channel": "Phone", "summary": "Completed onboarding call."},
    ).status_code == 201

    # 9. Document Vault upload
    vault_resp = client.post(
        "/api/vault/documents",
        headers=bidder_headers,
        data={
            "owner_type": "company",
            "document_category": "gst_document",
            "file": (io.BytesIO(b"GST Certificate 27AABCH1234F1Z5"), "gst_cert.txt"),
        },
        content_type="multipart/form-data",
    )
    assert vault_resp.status_code == 201

    # 10. Reports PDF & Excel exports + Admin Settings & Backup
    assert client.get("/api/reports/export/pdf", headers=admin_headers).status_code == 200
    assert client.get("/api/reports/export/excel", headers=admin_headers).status_code == 200
    assert client.get("/api/admin/backup", headers=admin_headers).status_code == 200
    assert client.put(
        "/api/settings",
        headers=admin_headers,
        json={"settings": [{"category": "general", "key": "platform_name", "value": "TenderSphere India Pro"}]},
    ).status_code == 200
