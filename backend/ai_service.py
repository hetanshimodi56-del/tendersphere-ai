"""AI Tender Assistant and Document Intelligence services grounded in authorized records.

Note: AI outputs are decision-support only. Never fabricate tender details,
eligibility rules, dates, or financial values. Missing fields are explicitly flagged.
"""

from datetime import datetime, timezone
import json
import re
import urllib.request
from models import Document, Tender
from services import get_setting

ADVISORY_NOTICE = (
    "Advisory AI output only — verify against official tender documents and obtain "
    "authorized human review before making any procurement or eligibility decision."
)

STOP_WORDS = {
    "the", "is", "are", "for", "and", "or", "with", "what", "which", "who",
    "how", "when", "where", "show", "find", "list", "give", "tell", "me",
    "about", "any", "all", "tenders", "tender", "bids", "bid", "in", "of",
    "to", "a", "an", "on", "by", "my", "our", "please", "can", "you", "explain",
}


def _extract_keywords(text: str):
    tokens = re.findall(r"[a-zA-Z0-9\-]+", (text or "").lower())
    return [t for t in tokens if len(t) > 1 and t not in STOP_WORDS]


def _days_until(dt):
    if not dt:
        return None
    target = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return (target - datetime.now(timezone.utc)).days


def _optional_llm_answer(system_prompt: str, user_prompt: str):
    """Call OpenAI-compatible LLM endpoint only if llm_api_key is configured."""
    api_key = get_setting("llm_api_key", "")
    if not api_key:
        return None

    model = get_setting("llm_model", "gpt-4o-mini") or "gpt-4o-mini"
    api_base = (get_setting("llm_api_base", "") or "https://api.openai.com/v1").rstrip("/")
    endpoint = f"{api_base}/chat/completions"

    payload = json.dumps({
        "model": model,
        "temperature": 0.1,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def analyze_document_text(file_name: str, text: str) -> dict:
    """Extract structured tender intelligence from uploaded PDF/DOCX/TXT content."""
    cleaned = (text or "").strip()
    if not cleaned:
        return {
            "summary": f"No extractable text found in {file_name}.",
            "eligibility_conditions": None,
            "emd_extracted": None,
            "tender_fee_extracted": None,
            "deadline_extracted": None,
            "required_certificates": None,
            "important_clauses": None,
            "missing_info": "Document appears scanned or empty; OCR/manual review required.",
        }

    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]

    emd_match = re.search(
        r"(?:earnest\s+money\s+deposit|emd)\s*[:\-]?\s*((?:rs\.?|inr|₹)?\s*[\d,]+(?:\.\d+)?(?:\s*(?:lakh|lakhs|crore|crores))?)",
        cleaned,
        re.IGNORECASE,
    )
    fee_match = re.search(
        r"(?:tender\s+fee|document\s+fee|processing\s+fee)\s*[:\-]?\s*((?:rs\.?|inr|₹)?\s*[\d,]+(?:\.\d+)?)",
        cleaned,
        re.IGNORECASE,
    )
    deadline_match = re.search(
        r"(?:submission\s+deadline|last\s+date(?:\s+of\s+submission)?|closing\s+date)\s*[:\-]?\s*([A-Za-z0-9,\-/: ]{6,40})",
        cleaned,
        re.IGNORECASE,
    )

    certs = sorted(
        set(
            re.findall(
                r"\b(ISO\s*\d{4,5}(?::\d{4})?|CMMI\s*Level\s*\d|GSTIN|PAN|MSME|Udyam|BIS|CE|MNRE|CERT-In)\b",
                cleaned,
                re.IGNORECASE,
            )
        )
    )

    elig_lines = [
        ln
        for ln in lines
        if any(k in ln.lower() for k in ("eligib", "turnover", "experience", "qualification", "criteria", "net worth"))
    ][:5]

    clause_lines = [
        ln
        for ln in lines
        if any(k in ln.lower() for k in ("penalty", "sla", "liquidated", "termination", "warranty", "bid validity", "arbitration", "emd", "forfeit"))
    ][:6]

    missing = []
    if not emd_match:
        missing.append("EMD amount not explicitly detected")
    if not fee_match:
        missing.append("Tender fee not explicitly detected")
    if not deadline_match:
        missing.append("Submission deadline not explicitly detected")
    if not elig_lines:
        missing.append("Structured eligibility clauses not explicitly detected")

    summary_lines = lines[:4]
    summary = " ".join(summary_lines)[:600]
    if len(cleaned) > 600:
        summary += "..."

    return {
        "summary": summary,
        "eligibility_conditions": "\n".join(elig_lines) if elig_lines else None,
        "emd_extracted": emd_match.group(1).strip() if emd_match else None,
        "tender_fee_extracted": fee_match.group(1).strip() if fee_match else None,
        "deadline_extracted": deadline_match.group(1).strip() if deadline_match else None,
        "required_certificates": ", ".join(certs) if certs else None,
        "important_clauses": "\n".join(clause_lines) if clause_lines else None,
        "missing_info": "; ".join(missing) if missing else "All primary procurement parameters detected.",
    }


def compare_documents(text_a: str, name_a: str, text_b: str, name_b: str) -> dict:
    """Compare two extracted tender documents across lines and key parameters."""
    analysis_a = analyze_document_text(name_a, text_a)
    analysis_b = analyze_document_text(name_b, text_b)

    lines_a = {ln.strip() for ln in (text_a or "").splitlines() if ln.strip()}
    lines_b = {ln.strip() for ln in (text_b or "").splitlines() if ln.strip()}

    added_in_b = sorted(lines_b - lines_a)[:20]
    removed_from_a = sorted(lines_a - lines_b)[:20]

    field_diffs = []
    for key, label in (
        ("emd_extracted", "EMD"),
        ("tender_fee_extracted", "Tender Fee"),
        ("deadline_extracted", "Deadline"),
        ("required_certificates", "Required Certificates"),
    ):
        val_a = analysis_a.get(key) or "Not detected"
        val_b = analysis_b.get(key) or "Not detected"
        if val_a != val_b:
            field_diffs.append({"field": label, "document_a": val_a, "document_b": val_b})

    return {
        "document_a": name_a,
        "document_b": name_b,
        "field_differences": field_diffs,
        "only_in_document_a": removed_from_a,
        "only_in_document_b": added_in_b,
        "advisory_notice": ADVISORY_NOTICE,
    }


def summarize_tender(tender: Tender) -> dict:
    """Generate a structured summary of a tender, its documents, and corrigendum history."""
    days_left = _days_until(tender.deadline)
    deadline_note = (
        f"{days_left} days remaining" if days_left is not None and days_left >= 0
        else "Submission deadline has passed" if days_left is not None
        else "Deadline not specified"
    )

    corrigendum_highlights = [
        f"{c.corrigendum_number} ({c.publication_date.strftime('%Y-%m-%d') if c.publication_date else 'N/A'}): {c.description}"
        for c in tender.corrigendums
    ]

    key_points = [
        f"Department: {tender.department} | Category: {tender.category} | Location: {tender.location}",
        f"Estimated Value: INR {tender.estimated_value:,.2f} | EMD: INR {tender.emd_amount:,.2f} | Tender Fee: INR {(tender.tender_fee or 0):,.2f}",
        f"Current Status: {tender.status} | Deadline: {tender.deadline.strftime('%Y-%m-%d %H:%M UTC') if tender.deadline else 'N/A'} ({deadline_note})",
    ]
    if tender.min_turnover or tender.min_experience_years:
        key_points.append(
            f"Minimum Thresholds: Turnover >= INR {(tender.min_turnover or 0):,.2f}, Experience >= {tender.min_experience_years or 0} years"
        )
    if tender.required_certifications:
        key_points.append(f"Required Certifications: {tender.required_certifications}")

    missing_fields = []
    if not tender.eligibility_criteria:
        missing_fields.append("Eligibility criteria text")
    if not tender.required_certifications:
        missing_fields.append("Structured required certifications")

    return {
        "tender_id": tender.id,
        "tender_number": tender.tender_number,
        "title": tender.title,
        "overview": tender.description,
        "key_points": key_points,
        "eligibility_summary": tender.eligibility_criteria or "Missing from tender record; verify official RFP document.",
        "missing_information": missing_fields,
        "corrigendum_count": len(tender.corrigendums),
        "corrigendum_highlights": corrigendum_highlights,
        "advisory_notice": ADVISORY_NOTICE,
    }


def check_eligibility(tender: Tender, company) -> dict:
    """Compare a bidder company profile against tender eligibility criteria."""
    checks = []

    if not company:
        return {
            "tender_id": tender.id,
            "tender_number": tender.tender_number,
            "overall_status": "Needs Review",
            "checks": [
                {
                    "criterion": "Company Profile",
                    "status": "Missing",
                    "detail": "No company profile found for this account. Complete your company profile first.",
                }
            ],
            "advisory_notice": ADVISORY_NOTICE,
        }

    if company.registration_id and company.gstin:
        checks.append({
            "criterion": "Company Registration & GSTIN",
            "status": "Matched",
            "detail": f"Registration ID ({company.registration_id}) and GSTIN ({company.gstin}) are recorded.",
        })
    else:
        checks.append({
            "criterion": "Company Registration & GSTIN",
            "status": "Missing",
            "detail": "Both registration ID and GSTIN should be updated on the company profile.",
        })

    req_turnover = tender.min_turnover or 0.0
    comp_turnover = company.annual_turnover or 0.0
    if req_turnover <= 0:
        checks.append({
            "criterion": "Annual Turnover Requirement",
            "status": "Needs Review",
            "detail": "No numeric minimum turnover configured on tender; verify RFP eligibility section.",
        })
    elif comp_turnover >= req_turnover:
        checks.append({
            "criterion": "Annual Turnover Requirement",
            "status": "Matched",
            "detail": f"Company turnover (INR {comp_turnover:,.2f}) meets minimum requirement (INR {req_turnover:,.2f}).",
        })
    else:
        checks.append({
            "criterion": "Annual Turnover Requirement",
            "status": "Missing",
            "detail": f"Company turnover (INR {comp_turnover:,.2f}) is below stated minimum (INR {req_turnover:,.2f}).",
        })

    req_exp = tender.min_experience_years or 0
    comp_exp = company.years_experience or 0
    if req_exp <= 0:
        checks.append({
            "criterion": "Prior Experience",
            "status": "Needs Review",
            "detail": "No numeric minimum years configured; verify technical experience clauses manually.",
        })
    elif comp_exp >= req_exp:
        checks.append({
            "criterion": "Prior Experience",
            "status": "Matched",
            "detail": f"{comp_exp} years recorded meets minimum {req_exp} years required.",
        })
    else:
        checks.append({
            "criterion": "Prior Experience",
            "status": "Missing",
            "detail": f"{comp_exp} years recorded is below {req_exp} years required.",
        })

    req_certs = [c.strip() for c in (tender.required_certifications or "").split(",") if c.strip()]
    comp_certs_raw = (company.certifications or "").lower()
    if not req_certs:
        checks.append({
            "criterion": "Certifications & Compliance",
            "status": "Needs Review",
            "detail": "Check tender document clauses for sector-specific certificates.",
        })
    else:
        missing_certs = [c for c in req_certs if c.lower() not in comp_certs_raw]
        if not missing_certs:
            checks.append({
                "criterion": "Certifications & Compliance",
                "status": "Matched",
                "detail": f"Profile lists required certifications: {', '.join(req_certs)}.",
            })
        else:
            checks.append({
                "criterion": "Certifications & Compliance",
                "status": "Needs Review",
                "detail": f"Unconfirmed or missing certifications in profile: {', '.join(missing_certs)}.",
            })

    statuses = {c["status"] for c in checks}
    if "Missing" in statuses:
        overall = "Gaps Identified"
    elif "Needs Review" in statuses:
        overall = "Needs Human Review"
    else:
        overall = "Likely Eligible (Subject to Review)"

    return {
        "tender_id": tender.id,
        "tender_number": tender.tender_number,
        "company_name": company.company_name,
        "overall_status": overall,
        "checks": checks,
        "advisory_notice": ADVISORY_NOTICE,
    }


def recommend_tenders(tenders: list, company) -> list:
    """Rank active tenders for a bidder company with transparent matching factors."""
    recommendations = []
    comp_sector = (company.sector or "").lower() if company else ""
    comp_loc = " ".join(filter(None, [company.state if company else "", company.city if company else "", company.location if company else ""])).lower()
    comp_turnover = (company.annual_turnover or 0.0) if company else 0.0

    for tender in tenders:
        if tender.status not in ("Published", "Amended"):
            continue
        score = 35
        reasons = []

        if comp_sector and (
            comp_sector in tender.category.lower()
            or comp_sector in tender.title.lower()
            or comp_sector in tender.description.lower()
        ):
            score += 30
            reasons.append(f"Matches company sector ({company.sector})")

        if comp_loc and (
            (tender.state and tender.state.lower() in comp_loc)
            or (tender.city and tender.city.lower() in comp_loc)
            or tender.location.lower() in comp_loc
        ):
            score += 15
            reasons.append(f"Located in target region ({tender.location})")

        if company and (tender.min_turnover or 0) <= comp_turnover and (tender.min_turnover or 0) > 0:
            score += 15
            reasons.append("Meets minimum annual turnover threshold")

        days_left = _days_until(tender.deadline)
        if days_left is not None and days_left >= 5:
            score += 5
            reasons.append(f"{days_left} days remaining before deadline")

        if not reasons:
            reasons.append("Active published opportunity matching general procurement feed")

        recommendations.append({
            "tender": tender.to_dict(),
            "match_score": min(score, 99),
            "reasons": reasons,
        })

    recommendations.sort(key=lambda item: item["match_score"], reverse=True)
    return recommendations[:6]


def answer_assistant_query(query: str, user, visible_tenders: list, user_bids: list) -> dict:
    """Answer natural-language questions grounded strictly in authorized tender records & documents."""
    cleaned = (query or "").strip()
    if not cleaned:
        return {
            "answer": "Please enter a question about tenders, corrigendums, deadlines, EMD/fees, documents, or your bids.",
            "references": [],
            "advisory_notice": ADVISORY_NOTICE,
        }

    q_lower = cleaned.lower()
    keywords = _extract_keywords(cleaned)
    references = []

    if any(word in q_lower for word in ("my bid", "my bids", "submitted", "bid status")) and user.role == "bidder":
        if not user_bids:
            return {
                "answer": "You have not submitted any bids yet. Open any Published or Amended tender to submit a bid before the deadline.",
                "references": [],
                "advisory_notice": ADVISORY_NOTICE,
            }
        lines = [f"You currently have {len(user_bids)} bid record(s):"]
        for b in user_bids[:6]:
            t_num = b.tender.tender_number if b.tender else f"Tender #{b.tender_id}"
            lines.append(f"- {b.bid_reference} for {t_num}: INR {b.bid_amount:,.2f} (Status: {b.status})")
            references.append({
                "type": "tender",
                "id": b.tender_id,
                "label": t_num,
                "title": b.tender.title if b.tender else "Tender",
            })
        return {"answer": "\n".join(lines), "references": references, "advisory_notice": ADVISORY_NOTICE}

    if any(word in q_lower for word in ("corrigendum", "corrigenda", "amendment", "amended", "changed")):
        amended = [t for t in visible_tenders if t.corrigendums]
        if not amended:
            return {
                "answer": "There are currently no corrigendums recorded on tenders you are authorized to view.",
                "references": [],
                "advisory_notice": ADVISORY_NOTICE,
            }
        lines = [f"Found {len(amended)} tender(s) with recorded corrigendums:"]
        for t in amended[:5]:
            latest = t.corrigendums[-1]
            lines.append(f"- {t.tender_number} ({t.title}): {len(t.corrigendums)} amendment(s). Latest ({latest.corrigendum_number}): {latest.description}")
            references.append({"type": "tender", "id": t.id, "label": t.tender_number, "title": t.title})
        return {"answer": "\n".join(lines), "references": references, "advisory_notice": ADVISORY_NOTICE}

    # Include extracted document text for visible tenders
    tender_docs_map = {}
    visible_ids = [t.id for t in visible_tenders]
    if visible_ids:
        docs = Document.query.filter(Document.owner_type == "tender", Document.owner_id.in_(visible_ids)).all()
        for doc in docs:
            if doc.extracted_text:
                tender_docs_map.setdefault(doc.owner_id, []).append(f"[{doc.file_name}]: {doc.extracted_text[:1500]}")

    scored = []
    for t in visible_tenders:
        doc_snippets = " ".join(tender_docs_map.get(t.id, []))
        haystack = " ".join([
            t.tender_number or "",
            t.title or "",
            t.department or "",
            t.category or "",
            t.state or "",
            t.city or "",
            t.location or "",
            t.description or "",
            t.eligibility_criteria or "",
            t.required_certifications or "",
            t.status or "",
            doc_snippets,
        ]).lower()
        hits = sum(1 for kw in keywords if kw in haystack)
        if t.tender_number.lower() in q_lower:
            hits += 8
        if hits > 0:
            scored.append((hits, t))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    if not scored and any(word in q_lower for word in ("deadline", "closing", "upcoming", "open", "active", "summary", "recommend")):
        active = [t for t in visible_tenders if t.status in ("Published", "Amended")]
        active.sort(key=lambda t: t.deadline)
        scored = [(1, t) for t in active[:5]]

    if not scored:
        return {
            "answer": (
                f"I searched {len(visible_tenders)} authorized tender record(s) and attached documents, but could not find "
                f"matching information for '{cleaned}'. Information may be missing from current records—try specifying a tender "
                "number (e.g., TS-2026-001), state, department, or keyword."
            ),
            "references": [],
            "advisory_notice": ADVISORY_NOTICE,
        }

    top_tenders = [t for _, t in scored[:4]]
    context_blocks = []
    for t in top_tenders:
        references.append({"type": "tender", "id": t.id, "label": t.tender_number, "title": t.title})
        doc_text = "\n".join(tender_docs_map.get(t.id, []))[:1200]
        context_blocks.append(
            f"Tender {t.tender_number}: {t.title}\n"
            f"Dept: {t.department} | Category: {t.category} | Location: {t.location} ({t.state or 'N/A'})\n"
            f"Status: {t.status} | Est. Value: INR {t.estimated_value:,.2f} | EMD: INR {t.emd_amount:,.2f} | Fee: INR {(t.tender_fee or 0):,.2f}\n"
            f"Deadline: {t.deadline.strftime('%Y-%m-%d %H:%M UTC') if t.deadline else 'Missing'}\n"
            f"Eligibility: {t.eligibility_criteria or 'Not explicitly specified'}\n"
            f"Required Certs: {t.required_certifications or 'Not explicitly specified'}\n"
            f"Corrigendums: {len(t.corrigendums)}\n"
            + (f"Extracted Document Context:\n{doc_text}" if doc_text else "")
        )

    # Attempt optional live LLM synthesis strictly grounded in retrieved context
    llm_response = _optional_llm_answer(
        "You are TenderSphere AI Assistant for Indian procurement. Answer ONLY from the provided tender records. "
        "Never invent dates, fees, or eligibility rules. Explicitly note if any requested detail is missing.",
        f"User question: {cleaned}\n\nAuthorized Tender Records:\n" + "\n---\n".join(context_blocks),
    )
    if llm_response:
        return {"answer": llm_response, "references": references, "advisory_notice": ADVISORY_NOTICE}

    lines = [f"Based on authorized TenderSphere records, here are {len(top_tenders)} relevant tender(s):"]
    for t in top_tenders:
        deadline_str = t.deadline.strftime("%Y-%m-%d") if t.deadline else "Missing"
        lines.append(
            f"- {t.tender_number} — {t.title} ({t.department}, {t.location}) | Status: {t.status} | "
            f"Est. Value: INR {t.estimated_value:,.2f} | EMD: INR {t.emd_amount:,.2f} | Fee: INR {(t.tender_fee or 0):,.2f} | Deadline: {deadline_str}"
        )
        if any(w in q_lower for w in ("eligib", "qualif", "certif", "condition", "require")):
            lines.append(f"  Eligibility: {t.eligibility_criteria or 'Missing from tender summary — review official document.'}")
            if t.required_certifications:
                lines.append(f"  Required Certificates: {t.required_certifications}")
        if t.corrigendums:
            lines.append(f"  Corrigendums ({len(t.corrigendums)}): Latest — {t.corrigendums[-1].corrigendum_number}: {t.corrigendums[-1].description}")

    return {
        "answer": "\n".join(lines),
        "references": references,
        "advisory_notice": ADVISORY_NOTICE,
    }
