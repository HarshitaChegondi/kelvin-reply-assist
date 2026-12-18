"""Deterministic reply drafting with an explicit safe-to-send boundary."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Any

TICKET_RE = re.compile(r"\bSR[-\s](\d{5})\b", re.IGNORECASE)
MALFORMED_TICKET_RE = re.compile(r"\bSR[-\s]\d{1,4}\b", re.IGNORECASE)
AADHAAR_RE = re.compile(r"\b\d{4}[ -]\d{4}[ -]\d{4}\b")
PHONE_RE = re.compile(r"(?:\+91[ -]?)?[6-9]\d{4}[ -]?\d{5}\b")


def extract_ticket(text: str) -> str | None:
    match = TICKET_RE.search(text)
    return f"SR-{match.group(1)}" if match else None


def redact_sensitive(text: str) -> tuple[str, list[str]]:
    flags: list[str] = []
    if AADHAAR_RE.search(text):
        text = AADHAAR_RE.sub("•••• •••• ••••", text)
        flags.append("government_id")
    if PHONE_RE.search(text):
        text = PHONE_RE.sub("+91 ••••• •••••", text)
        flags.append("phone_number")
    return text, flags


def _friendly_date(value: str) -> str:
    return datetime.strptime(value, "%Y-%m-%d").strftime("%A, %d %B")


def _status_reply(ticket: dict[str, Any]) -> str:
    ref = ticket["ticket"]
    product = ticket["product"]
    status = ticket["status"]
    if status == "scheduled":
        date = _friendly_date(ticket["visit_date"])
        slot = ticket["slot"].replace(":00", "")
        return (
            f"Hello,\n\n{ref} for your {product} is scheduled for {date}, "
            f"between {slot}. Please keep your phone available in case the technician calls.\n\n"
            "Regards,\nKelvin Customer Care"
        )
    if status == "awaiting_part":
        return (
            f"Hello,\n\n{ref} for your {product} is waiting for a replacement part, so a visit date "
            "has not been confirmed yet. Our service team will contact you when the part is available.\n\n"
            "Regards,\nKelvin Customer Care"
        )
    if status == "unassigned":
        return (
            f"Hello,\n\n{ref} for your {product} is open and waiting for a technician to be assigned. "
            "We do not have a confirmed visit time yet; the team will contact you once it is assigned.\n\n"
            "Regards,\nKelvin Customer Care"
        )
    return (
        f"Hello,\n\nWe found {ref}, but its current status needs a colleague to check before we "
        "confirm the next step. We have added it to the review queue.\n\nRegards,\nKelvin Customer Care"
    )


def _review_reply(category: str, ticket: str | None) -> str:
    ref = f" for {ticket}" if ticket else ""
    templates = {
        "safety": (
            "Hello,\n\nPlease keep the appliance unplugged and do not use it. Keep it away from "
            "flammable materials. If there is smoke or fire, move to safety and call local emergency "
            "services. A Kelvin safety specialist will review this urgently.\n\nRegards,\nKelvin Customer Care"
        ),
        "refund": f"Hello,\n\nWe are checking the return and refund{ref}. A customer care colleague will verify the payment status and reply with a confirmed update.\n\nRegards,\nKelvin Customer Care",
        "cancellation": f"Hello,\n\nWe received your cancellation request{ref}. A colleague will confirm it after checking that no technician is already on the way.\n\nRegards,\nKelvin Customer Care",
        "complaint": f"Hello,\n\nThank you for telling us about this{ref}. We are sorry about your experience. A senior customer care colleague will review the service history and contact you directly.\n\nRegards,\nKelvin Customer Care",
        "sensitive_data": f"Hello,\n\nWe received your warranty message{ref}. For your privacy, a trained colleague will review the documents in our secure system and reply with the next step.\n\nRegards,\nKelvin Customer Care",
        "installation": "Hello,\n\nThanks for contacting Kelvin about installation. A customer care colleague will confirm product eligibility, location and charges before booking a visit.\n\nRegards,\nKelvin Customer Care",
        "vendor": "Hello,\n\nThank you for the reminder. We have routed this invoice to our accounts team for verification.\n\nRegards,\nKelvin Home Appliances",
        "sales": "Hello,\n\nThank you for reaching out. We have routed your note to the appropriate business team.\n\nRegards,\nKelvin Home Appliances",
        "unknown_ticket": "Hello,\n\nWe could not safely match the service number in this message to the current ticket export. A colleague will check it and reply with a confirmed update.\n\nRegards,\nKelvin Customer Care",
    }
    return templates[category]


def process_inbox(payload: dict[str, Any]) -> list[dict[str, Any]]:
    tickets = {t["ticket"]: t for t in payload["open_tickets_export"]["tickets"]}
    ticket_counts = Counter(
        ticket for message in payload["inbox"] if (ticket := extract_ticket(message["subject"] + " " + message["body"]))
    )
    results: list[dict[str, Any]] = []

    for message in payload["inbox"]:
        combined = f'{message["subject"]} {message["body"]}'
        lower = combined.lower()
        ticket_id = extract_ticket(combined)
        redacted_body, pii_flags = redact_sensitive(message["body"])
        category = "service_status"
        priority = "normal"
        reason = "Exact ticket match; reply uses only the field-service export."
        safe = True

        if any(term in lower for term in ("burning", "smoke", "fire", "electric shock")):
            category, priority, safe = "safety", "urgent", False
            reason = "Potential appliance safety incident; send safety guidance and require urgent review."
        elif pii_flags:
            category, priority, safe = "sensitive_data", "high", False
            reason = "Sensitive identifier detected and masked; keep it out of automated processing."
        elif "refund" in lower or "returned" in lower:
            category, safe = "refund", False
            reason = "Refund timing is not present in the supplied systems."
        elif "cancel" in lower:
            category, safe = "cancellation", False
            reason = "Cancellation changes a live service request and needs confirmation."
        elif any(term in lower for term in ("rude", "extra in cash", "consumer forum", "third visit", "third mail", "very disappointed")):
            category, priority, safe = "complaint", "high", False
            reason = "Complaint, repeat failure or conduct allegation needs ownership by a person."
        elif "invoice" in lower and "payment" in lower:
            category, safe = "vendor", False
            reason = "Vendor finance mail is outside customer-support automation."
        elif "partnership" in lower or "platform used by" in lower:
            category, safe = "sales", False
            reason = "Sales outreach is not a customer support request."
        elif "installation" in lower:
            category, safe = "installation", False
            reason = "Eligibility and charges are not in the supplied data."
        elif MALFORMED_TICKET_RE.search(combined) or (ticket_id and ticket_id not in tickets) or not ticket_id:
            category, safe = "unknown_ticket", False
            reason = "No exact five-digit service ticket could be matched to the export."
        elif ticket_id in tickets and tickets[ticket_id]["status"] not in {"scheduled", "awaiting_part", "unassigned"}:
            category, safe = "complaint", False
            reason = "The ticket status cannot support a reliable automatic status reply."

        draft = _status_reply(tickets[ticket_id]) if safe and ticket_id else _review_reply(category, ticket_id)
        results.append({
            "id": message["id"],
            "received": message["received"],
            "subject": message["subject"],
            "body": redacted_body,
            "ticket": ticket_id,
            "category": category,
            "priority": priority,
            "decision": "ready_to_send" if safe else "needs_review",
            "confidence": 0.98 if safe else 0.93,
            "reason": reason,
            "risk_flags": pii_flags,
            "thread_messages": ticket_counts.get(ticket_id, 1) if ticket_id else 1,
            "draft": draft,
            "evidence": tickets.get(ticket_id),
        })
    return results

