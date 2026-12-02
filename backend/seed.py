"""Idempotent database seed script for TenderSphere AI (all 18 modules)."""

from datetime import datetime, timedelta, timezone
import json
from app import create_app
from extensions import db
from models import (
    AmendmentHistory,
    AuditLog,
    Bid,
    CRMCommunication,
    CRMLead,
    Category,
    Company,
    Complaint,
    Corrigendum,
    Department,
    Document,
    DocumentAnalysis,
    EMDPayment,
    Evaluation,
    FavouriteTender,
    Notification,
    Permission,
    Role,
    RolePermission,
    SystemSetting,
    Tender,
    Transaction,
    User,
)


def seed_database():
    app = create_app()
    with app.app_context():
        db.create_all()

        if User.query.filter_by(email="admin@tendersphere.local").first():
            print("Seed data already exists. Skipping duplicate insertion.")
            return

        now = datetime.now(timezone.utc)

        # 1. Roles & Permissions
        role_defs = [
            ("super_admin", "Super Admin", "Full platform, user, security, and system configuration access"),
            ("tender_authority", "Tender Authority", "Create, publish, amend, and award tenders"),
            ("bidder", "Company / Bidder", "Discover tenders, submit bids, pay EMD, manage vault"),
            ("technical_evaluator", "Technical Evaluator", "Review technical submissions, eligibility, and docs"),
            ("financial_evaluator", "Financial Evaluator", "Compare financial bids, L1 ranking, and EMD records"),
            ("public_viewer", "Public Viewer", "Read-only access to published public tender notices"),
        ]
        roles = {}
        for r_name, r_disp, r_desc in role_defs:
            r = Role(name=r_name, display_name=r_disp, description=r_desc, is_system=True)
            db.session.add(r)
            roles[r_name] = r

        perm_defs = [
            ("tenders.view", "Tenders", "Browse and inspect published tenders"),
            ("tenders.manage", "Tenders", "Create, edit, publish, cancel, and extend tenders"),
            ("corrigendums.manage", "Corrigendums", "Publish amendments and view field diffs"),
            ("bids.submit", "Bids", "Submit and withdraw bids"),
            ("bids.evaluate", "Evaluation", "Score technical and financial submissions"),
            ("finance.manage", "Finance", "Verify and refund EMD/tender fee payments"),
            ("crm.manage", "CRM", "Manage company enquiries, leads, and follow-ups"),
            ("admin.manage", "Administration", "Manage users, roles, departments, settings, and backups"),
        ]
        perms = {}
        for p_code, p_mod, p_desc in perm_defs:
            p = Permission(code=p_code, module=p_mod, description=p_desc)
            db.session.add(p)
            perms[p_code] = p

        db.session.flush()

        role_perm_map = {
            "super_admin": list(perms.keys()),
            "tender_authority": ["tenders.view", "tenders.manage", "corrigendums.manage", "finance.manage", "crm.manage"],
            "bidder": ["tenders.view", "bids.submit"],
            "technical_evaluator": ["tenders.view", "bids.evaluate"],
            "financial_evaluator": ["tenders.view", "bids.evaluate", "finance.manage"],
            "public_viewer": ["tenders.view"],
        }
        for r_name, codes in role_perm_map.items():
            for code in codes:
                db.session.add(RolePermission(role_id=roles[r_name].id, permission_id=perms[code].id))

        # 2. Departments & Categories
        depts = [
            Department(name="Ministry of Electronics & IT", code="MEITY", ministry_or_org="Government of India", state="Delhi"),
            Department(name="Municipal Smart City Corporation", code="MSCC", ministry_or_org="Urban Development Dept", state="Maharashtra"),
            Department(name="State Health & Family Welfare", code="SHFW", ministry_or_org="Health Directorate", state="Maharashtra"),
            Department(name="Department of Renewable Energy", code="MNRE-ST", ministry_or_org="Energy Dept", state="Karnataka"),
            Department(name="Public Works & Highways", code="PWD-NH", ministry_or_org="Infrastructure Board", state="Gujarat"),
        ]
        cats = [
            Category(name="IT & Cloud Infrastructure", code="IT-CLOUD", description="Cloud, cybersecurity, ERP, and software modernization"),
            Category(name="Smart City & Energy", code="SMART-ENG", description="IoT, LED lighting, solar microgrids, and BESS"),
            Category(name="Healthcare & Medical", code="HEALTH-MED", description="Hospital equipment, diagnostics, and cold chain"),
            Category(name="Civil & Infrastructure", code="CIVIL-INF", description="Roads, bridges, smart buildings, and water supply"),
        ]
        db.session.add_all(depts + cats)
        db.session.flush()

        # 3. Users (Section 17.4 demo credentials + evaluator + public viewer)
        admin = User(name="System Super Admin", email="admin@tendersphere.local", phone="+91-9810010001", role="super_admin")
        admin.set_password("Admin@12345")

        authority = User(name="Priya Nair (Procurement Authority)", email="authority@tendersphere.local", phone="+91-9820020002", role="tender_authority")
        authority.set_password("Authority@123")

        bidder = User(name="Arjun Mehta", email="bidder@tendersphere.local", phone="+91-9820030003", role="bidder")
        bidder.set_password("Bidder@12345")

        bidder2 = User(name="Sneha Kulkarni", email="apex.infra@tendersphere.local", phone="+91-9845040004", role="bidder")
        bidder2.set_password("Bidder@12345")

        tech_eval = User(name="Dr. Vikram Rao", email="tech.eval@tendersphere.local", phone="+91-9811050005", role="technical_evaluator")
        tech_eval.set_password("Eval@12345")

        fin_eval = User(name="Meera Iyer", email="fin.eval@tendersphere.local", phone="+91-9811060006", role="financial_evaluator")
        fin_eval.set_password("Eval@12345")

        viewer = User(name="Citizen Public Viewer", email="viewer@tendersphere.local", phone="+91-9800070007", role="public_viewer")
        viewer.set_password("Viewer@12345")

        db.session.add_all([admin, authority, bidder, bidder2, tech_eval, fin_eval, viewer])
        db.session.flush()

        # 4. Bidder Companies
        comp1 = Company(
            user_id=bidder.id,
            company_name="Horizon Cloud & Systems Pvt Ltd",
            registration_id="CIN-U72900MH2018PTC104210",
            gstin="27AABCH1234F1Z5",
            pan_number="AABCH1234F",
            contact_email="bidder@tendersphere.local",
            phone="+91-22-40018800",
            website="https://horizoncloud.example.in",
            sector="IT & Cloud Infrastructure",
            state="Maharashtra",
            city="Mumbai",
            location="Mumbai, Maharashtra",
            annual_turnover=85000000.0,
            years_experience=7,
            certifications="ISO 27001, ISO 9001, CMMI Level 3",
            msme_registered=True,
        )
        comp2 = Company(
            user_id=bidder2.id,
            company_name="Apex Urban Infrastructure Ltd",
            registration_id="CIN-U45200KA2015PLC088312",
            gstin="29AABCA9876K1Z2",
            pan_number="AABCA9876K",
            contact_email="apex.infra@tendersphere.local",
            phone="+91-80-41129900",
            website="https://apexurban.example.in",
            sector="Smart City & Energy",
            state="Karnataka",
            city="Bengaluru",
            location="Bengaluru, Karnataka",
            annual_turnover=140000000.0,
            years_experience=10,
            certifications="ISO 9001, ISO 14001",
            msme_registered=False,
        )
        db.session.add_all([comp1, comp2])
        db.session.flush()

        # 5. Tenders across Indian states
        t1 = Tender(
            tender_number="TS-2026-001",
            title="Enterprise Cloud Migration & SOC Modernization",
            department_id=depts[0].id,
            department=depts[0].name,
            category_id=cats[0].id,
            category=cats[0].name,
            state="Delhi",
            city="New Delhi",
            location="New Delhi, Delhi",
            description=(
                "Comprehensive migration of legacy e-governance workloads to a sovereign cloud environment "
                "with 24x7 Security Operations Center (SOC) monitoring, automated backups, and disaster recovery."
            ),
            eligibility_criteria=(
                "Minimum 5 years of enterprise cloud deployment experience, ISO 27001 certification, "
                "and minimum annual turnover of INR 5 Crore in the last 3 financial years."
            ),
            min_turnover=50000000.0,
            min_experience_years=5,
            required_certifications="ISO 27001, ISO 9001",
            estimated_value=42000000.0,
            emd_amount=850000.0,
            tender_fee=15000.0,
            publication_date=now - timedelta(days=10),
            deadline=now + timedelta(days=18),
            status="Amended",
            is_public=True,
            assigned_evaluator_id=tech_eval.id,
            created_by=authority.id,
        )

        t2 = Tender(
            tender_number="TS-2026-002",
            title="Smart LED Streetlight & IoT Command Network",
            department_id=depts[1].id,
            department=depts[1].name,
            category_id=cats[1].id,
            category=cats[1].name,
            state="Maharashtra",
            city="Mumbai",
            location="Mumbai, Maharashtra",
            description=(
                "Supply, installation, and 5-year AMC of 12,000 smart dimmable LED streetlights integrated "
                "with LoRaWAN gateways and central energy telemetry dashboard."
            ),
            eligibility_criteria=(
                "Prior execution of at least 2 municipal IoT or energy projects, ISO 9001 certification, "
                "and minimum annual turnover of INR 6 Crore."
            ),
            min_turnover=60000000.0,
            min_experience_years=4,
            required_certifications="ISO 9001",
            estimated_value=68000000.0,
            emd_amount=1200000.0,
            tender_fee=25000.0,
            publication_date=now - timedelta(days=6),
            deadline=now + timedelta(days=5),
            status="Published",
            is_public=True,
            created_by=authority.id,
        )

        t3 = Tender(
            tender_number="TS-2026-003",
            title="District Hospital Diagnostic & Cold-Chain Supply",
            department_id=depts[2].id,
            department=depts[2].name,
            category_id=cats[2].id,
            category=cats[2].name,
            state="Maharashtra",
            city="Pune",
            location="Pune, Maharashtra",
            description=(
                "Procurement of automated hematology analyzers, vaccine cold-chain monitoring sensors, "
                "and calibration support across 18 district health facilities."
            ),
            eligibility_criteria=(
                "Authorized OEM or Class-1 medical supplier with ISO 13485 compliance and 3+ years service network."
            ),
            min_turnover=30000000.0,
            min_experience_years=3,
            required_certifications="ISO 13485",
            estimated_value=24500000.0,
            emd_amount=500000.0,
            tender_fee=10000.0,
            publication_date=now - timedelta(days=4),
            deadline=now + timedelta(days=12),
            status="Published",
            is_public=True,
            created_by=authority.id,
        )

        t4 = Tender(
            tender_number="TS-2026-004",
            title="Campus Solar Microgrid & Battery Storage Phase II",
            department_id=depts[3].id,
            department=depts[3].name,
            category_id=cats[1].id,
            category=cats[1].name,
            state="Karnataka",
            city="Bengaluru",
            location="Bengaluru, Karnataka",
            description=(
                "Design, engineering, procurement, and commissioning of 2.5 MW rooftop solar PV array "
                "coupled with 1 MWh LFP battery energy storage system."
            ),
            eligibility_criteria="MNRE empaneled integrator with minimum 5 years grid-tied solar experience.",
            min_turnover=75000000.0,
            min_experience_years=5,
            required_certifications="ISO 9001, ISO 14001",
            estimated_value=95000000.0,
            emd_amount=1500000.0,
            tender_fee=30000.0,
            publication_date=now - timedelta(days=22),
            deadline=now - timedelta(days=2),
            status="Under Evaluation",
            is_public=True,
            assigned_evaluator_id=tech_eval.id,
            created_by=authority.id,
        )

        t5 = Tender(
            tender_number="TS-2026-005",
            title="AI-Assisted Document Digitization & Archival Portal",
            department_id=depts[0].id,
            department=depts[0].name,
            category_id=cats[0].id,
            category=cats[0].name,
            state="Telangana",
            city="Hyderabad",
            location="Hyderabad, Telangana",
            description=(
                "High-speed OCR digitization of 4 million land and procurement records with metadata indexing "
                "and role-based retrieval portal."
            ),
            eligibility_criteria="Proven OCR/document workflow implementation in government or banking sector.",
            min_turnover=20000000.0,
            min_experience_years=3,
            required_certifications="ISO 27001",
            estimated_value=18500000.0,
            emd_amount=350000.0,
            tender_fee=5000.0,
            publication_date=None,
            deadline=now + timedelta(days=30),
            status="Draft",
            is_public=False,
            created_by=authority.id,
        )

        t6 = Tender(
            tender_number="TS-2026-006",
            title="Smart Highway Toll & ANPR Corridor System",
            department_id=depts[4].id,
            department=depts[4].name,
            category_id=cats[3].id,
            category=cats[3].name,
            state="Gujarat",
            city="Ahmedabad",
            location="Ahmedabad, Gujarat",
            description=(
                "Deployment of AI-based Automatic Number Plate Recognition (ANPR) cameras, FASTag lanes, "
                "and fiber command center along 120 km expressway corridor."
            ),
            eligibility_criteria="Minimum 5 years highway ITS execution and INR 8 Crore turnover.",
            min_turnover=80000000.0,
            min_experience_years=5,
            required_certifications="ISO 9001, ISO 27001",
            estimated_value=112000000.0,
            emd_amount=2000000.0,
            tender_fee=35000.0,
            publication_date=now - timedelta(days=8),
            deadline=now + timedelta(days=22),
            status="Published",
            is_public=True,
            created_by=authority.id,
        )

        db.session.add_all([t1, t2, t3, t4, t5, t6])
        db.session.flush()

        # Favourite tender for bidder
        db.session.add(FavouriteTender(user_id=bidder.id, tender_id=t1.id))

        # 6. Corrigendums + Amendment History
        corr1 = Corrigendum(
            tender_id=t1.id,
            corrigendum_number="CORR-2026-001-A",
            publication_date=now - timedelta(days=3),
            description="Extended submission deadline by 7 days and clarified SOC Tier-2 SLA response time (15 minutes).",
            revised_deadline=now + timedelta(days=18),
            revised_fields_json=json.dumps({
                "deadline": {
                    "previous": (now + timedelta(days=11)).isoformat(),
                    "revised": (now + timedelta(days=18)).isoformat(),
                }
            }),
            attachment_name="Corrigendum_001_SOC_Clarifications.pdf",
            created_by=authority.id,
        )
        db.session.add(corr1)
        db.session.flush()

        db.session.add_all([
            AmendmentHistory(
                tender_id=t1.id,
                corrigendum_id=corr1.id,
                field_name="deadline",
                old_value=(now + timedelta(days=11)).strftime("%Y-%m-%d"),
                new_value=(now + timedelta(days=18)).strftime("%Y-%m-%d"),
                changed_by=authority.id,
            ),
            AmendmentHistory(
                tender_id=t1.id,
                corrigendum_id=corr1.id,
                field_name="status",
                old_value="Published",
                new_value="Amended",
                changed_by=authority.id,
            ),
        ])

        # 7. Document Vault items
        doc1 = Document(
            owner_type="tender",
            owner_id=t1.id,
            document_category="tender_document",
            file_name="RFP_Cloud_SOC_Modernization_v1.pdf",
            storage_key="seed_rfp_ts_2026_001.pdf",
            version=1,
            mime_type="application/pdf",
            file_size=2451200,
            is_public=True,
            extracted_text=(
                "RFP TS-2026-001: Enterprise Cloud Migration & SOC Modernization.\n"
                "EMD: INR 8,50,000 | Tender Fee: INR 15,000.\n"
                "Eligibility: Minimum 5 years enterprise cloud deployment, ISO 27001 certification, INR 5 Crore annual turnover.\n"
                "SLA Penalty Clause: Tier-2 SOC incident response within 15 minutes."
            ),
            uploaded_by=authority.id,
        )
        doc2 = Document(
            owner_type="company",
            owner_id=comp1.id,
            document_category="gst_document",
            file_name="Horizon_GST_Registration_27AABCH1234F1Z5.pdf",
            storage_key="seed_gst_horizon.pdf",
            version=1,
            mime_type="application/pdf",
            file_size=412000,
            is_public=False,
            expiry_date=now + timedelta(days=18),
            extracted_text="GSTIN Certificate 27AABCH1234F1Z5 for Horizon Cloud & Systems Pvt Ltd.",
            uploaded_by=bidder.id,
        )
        doc3 = Document(
            owner_type="company",
            owner_id=comp1.id,
            document_category="company_certificate",
            file_name="ISO_27001_Certificate_Horizon.pdf",
            storage_key="seed_iso27001_horizon.pdf",
            version=1,
            mime_type="application/pdf",
            file_size=628000,
            is_public=False,
            expiry_date=now + timedelta(days=180),
            extracted_text="ISO/IEC 27001:2022 Information Security Management Certificate.",
            uploaded_by=bidder.id,
        )
        db.session.add_all([doc1, doc2, doc3])
        db.session.flush()

        # 8. Sample Document Analysis history
        db.session.add(
            DocumentAnalysis(
                document_id=doc1.id,
                tender_id=t1.id,
                file_name=doc1.file_name,
                extracted_text=doc1.extracted_text,
                summary="Enterprise Cloud Migration & 24x7 SOC Modernization RFP for MeitY.",
                eligibility_conditions="Minimum 5 years cloud experience, INR 5 Crore turnover, ISO 27001.",
                emd_extracted="INR 8,50,000",
                tender_fee_extracted="INR 15,000",
                deadline_extracted=(now + timedelta(days=18)).strftime("%Y-%m-%d"),
                required_certificates="ISO 27001, ISO 9001",
                important_clauses="SLA Penalty Clause: Tier-2 SOC incident response within 15 minutes.",
                missing_info="All primary procurement parameters detected.",
                analyzed_by=authority.id,
            )
        )

        # 9. Bids, Evaluations & EMD Payments
        b1 = Bid(
            tender_id=t1.id,
            bidder_id=bidder.id,
            company_id=comp1.id,
            bid_reference="BID-2026-1001",
            bid_amount=39800000.0,
            technical_proposal="Zero-downtime phased cloud migration using Terraform IaC, SIEM integration, and 24x7 CERT-In aligned SOC.",
            emd_reference="UTR-HDFC-99201841",
            tender_fee_reference="FEE-HDFC-99201842",
            compliance_notes="ISO 27001 and ISO 9001 certificates attached; meets turnover criteria.",
            submitted_at=now - timedelta(days=2),
            status="Submitted",
        )
        b2 = Bid(
            tender_id=t4.id,
            bidder_id=bidder2.id,
            company_id=comp2.id,
            bid_reference="BID-2026-1002",
            bid_amount=91500000.0,
            technical_proposal="Tier-1 mono-PERC bifacial modules with liquid-cooled LFP BESS and SCADA telemetry.",
            emd_reference="BG-ICICI-441209",
            tender_fee_reference="FEE-ICICI-441210",
            compliance_notes="MNRE empaneled; 10 years solar EPC track record.",
            submitted_at=now - timedelta(days=5),
            status="Under Review",
        )
        db.session.add_all([b1, b2])
        db.session.flush()

        db.session.add(
            Evaluation(
                bid_id=b2.id,
                evaluator_id=tech_eval.id,
                evaluation_type="technical",
                eligibility_verified=True,
                documents_verified=True,
                score=88.5,
                rank_order=1,
                remarks="Strong technical architecture and verified BESS safety compliance.",
                recommendation="Qualified",
                approval_status="Approved",
                approved_by=authority.id,
                approved_at=now - timedelta(days=1),
            )
        )

        p1 = EMDPayment(
            tender_id=t1.id,
            bid_id=b1.id,
            company_id=comp1.id,
            user_id=bidder.id,
            payment_type="EMD",
            amount=850000.0,
            payment_mode="NEFT/RTGS",
            gateway_provider="razorpay",
            payment_reference="UTR-HDFC-99201841",
            status="Verified",
            remarks="Verified against bank statement",
        )
        p2 = EMDPayment(
            tender_id=t1.id,
            bid_id=b1.id,
            company_id=comp1.id,
            user_id=bidder.id,
            payment_type="Tender Fee",
            amount=15000.0,
            payment_mode="Online Gateway",
            gateway_provider="razorpay",
            payment_reference="FEE-HDFC-99201842",
            status="Paid",
        )
        db.session.add_all([p1, p2])
        db.session.flush()

        db.session.add_all([
            Transaction(
                emd_payment_id=p1.id,
                user_id=bidder.id,
                transaction_ref="TXN-SEED-1001",
                amount=850000.0,
                currency="INR",
                tx_type="Debit",
                status="Success",
            ),
            Transaction(
                emd_payment_id=p2.id,
                user_id=bidder.id,
                transaction_ref="TXN-SEED-1002",
                amount=15000.0,
                currency="INR",
                tx_type="Debit",
                status="Success",
            ),
        ])

        # 10. CRM Leads & Communications
        lead1 = CRMLead(
            company_id=comp1.id,
            company_name="Horizon Cloud & Systems Pvt Ltd",
            contact_person="Arjun Mehta",
            email="bidder@tendersphere.local",
            phone="+91-9820030003",
            state="Maharashtra",
            city="Mumbai",
            enquiry_subject="Pre-bid clarification regarding sovereign cloud region & SOC SLA",
            status="Qualified",
            assigned_to=authority.id,
            next_follow_up=now + timedelta(days=3),
            notes="Clarified via Corrigendum CORR-2026-001-A.",
        )
        lead2 = CRMLead(
            company_name="Bharat Grid Solutions Pvt Ltd",
            contact_person="Kiran Deshmukh",
            email="kiran@bharatgrid.example.in",
            phone="+91-9765011223",
            state="Gujarat",
            city="Ahmedabad",
            enquiry_subject="Onboarding & MSME EMD exemption enquiry for Smart Highway ITS",
            status="New",
            assigned_to=authority.id,
            next_follow_up=now + timedelta(days=2),
            notes="Requested Udyam MSME verification checklist.",
        )
        db.session.add_all([lead1, lead2])
        db.session.flush()
        db.session.add(
            CRMCommunication(
                lead_id=lead1.id,
                user_id=authority.id,
                channel="Email",
                summary="Sent SOC Tier-2 SLA clarification and updated submission timeline.",
            )
        )

        # 11. Sample Complaint
        db.session.add(
            Complaint(
                user_id=bidder.id,
                tender_id=t1.id,
                subject="Clarification needed on ISO 27001 audit validity window",
                category="Eligibility Criteria",
                description="Requesting confirmation whether ISO 27001:2013 certificates under transition to 2022 are accepted.",
                status="Open",
            )
        )

        # 12. System Settings
        default_settings = [
            ("general", "platform_name", "TenderSphere AI India", False, "Displayed platform title"),
            ("general", "default_currency", "INR", False, "Default procurement currency"),
            ("website", "support_email", "support@tendersphere.local", False, "Public support email"),
            ("website", "enable_public_portal", "true", False, "Allow unauthenticated browsing of public tenders"),
            ("email", "smtp_host", "", False, "SMTP server host for outbound email alerts"),
            ("email", "smtp_port", "587", False, "SMTP server port"),
            ("email", "smtp_user", "", False, "SMTP username"),
            ("email", "smtp_password", "", True, "SMTP password / app token"),
            ("ai", "llm_provider", "openai", False, "Configured LLM provider"),
            ("ai", "llm_model", "gpt-4o-mini", False, "Model ID for AI Assistant synthesis"),
            ("ai", "llm_api_key", "", True, "LLM API key (stored server-side only)"),
            ("payment", "payment_gateway_provider", "razorpay", False, "Payment gateway provider (razorpay/payu)"),
            ("payment", "payment_gateway_key_id", "", False, "Gateway key ID"),
            ("payment", "payment_gateway_key_secret", "", True, "Gateway key secret"),
            ("notifications", "deadline_reminder_days", "7", False, "Days prior to deadline to trigger reminders"),
            ("backup", "backup_retention_days", "30", False, "Retention policy for automated DB snapshots"),
        ]
        for cat, k, v, secret, desc in default_settings:
            db.session.add(SystemSetting(category=cat, key=k, value=v, is_secret=secret, description=desc))

        # 13. Notifications & Audit Logs
        db.session.add_all([
            Notification(
                user_id=bidder.id,
                tender_id=t1.id,
                title="Corrigendum Published",
                message="Corrigendum CORR-2026-001-A published for TS-2026-001: submission deadline extended.",
                notification_type="corrigendum",
            ),
            Notification(
                user_id=authority.id,
                tender_id=t1.id,
                title="New Bid Received",
                message="New bid BID-2026-1001 submitted for TS-2026-001.",
                notification_type="bid_submission",
            ),
            AuditLog(
                user_id=authority.id,
                action="PUBLISH_TENDER",
                entity_type="tender",
                entity_id=t1.id,
                details="Published TS-2026-001 and subsequent corrigendum CORR-2026-001-A.",
            ),
            AuditLog(
                user_id=bidder.id,
                action="SUBMIT_BID",
                entity_type="bid",
                entity_id=b1.id,
                details="Submitted bid BID-2026-1001 for TS-2026-001.",
            ),
        ])

        db.session.commit()
        print("TenderSphere AI enterprise seed data inserted successfully.")


if __name__ == "__main__":
    seed_database()
