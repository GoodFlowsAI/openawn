"""A lead: a visitor's name and phone or email, left when the agent wasn't sure."""

import re
import uuid
from dataclasses import dataclass
from datetime import datetime

PER_VISITOR = 5  # leads one visitor may leave in an hour
PER_AGENT = 100  # leads one agent may take in an hour


@dataclass(frozen=True)
class LeadDetails:
    name: str
    phone: str | None
    email: str | None
    question: str | None


@dataclass(frozen=True)
class Lead:
    id: uuid.UUID
    agent_id: uuid.UUID
    conversation_id: uuid.UUID | None
    name: str
    phone: str | None
    email: str | None
    question: str | None
    created_at: datetime
    emailed_at: datetime | None


class InvalidLeadError(ValueError):
    pass


class LeadsRateLimitedError(Exception):
    pass


def clean_details(
    name: str, phone: str | None, email: str | None, question: str | None
) -> LeadDetails:
    """Trimmed details; needs a name and a phone number or an email address."""
    name = " ".join(name.split())
    phone = " ".join((phone or "").split()) or None
    email = (email or "").strip().lower() or None
    question = (question or "").strip() or None
    if not name:
        raise InvalidLeadError("Please add your name.")
    if phone is None and email is None:
        raise InvalidLeadError("Please add a phone number or an email address.")
    if phone is not None and not looks_like_phone(phone):
        raise InvalidLeadError("That doesn't look like a phone number.")
    if email is not None and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise InvalidLeadError("That doesn't look like an email address.")
    return LeadDetails(name, phone, email, question)


def looks_like_phone(phone: str) -> bool:
    """+, digits and the usual separators, with 6 to 15 digits (any country)."""
    return (
        bool(re.fullmatch(r"\+?[\d\s().-]+", phone)) and 6 <= sum(c.isdigit() for c in phone) <= 15
    )
