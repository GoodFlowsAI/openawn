import uuid
from datetime import UTC, datetime

import pytest

from app.features.leads.domain.lead import InvalidLeadError, Lead, clean_details
from app.features.leads.domain.lead_email import lead_email


def test_details_are_trimmed() -> None:
    details = clean_details("  Asha   K ", " +91 98765 43210 ", " Asha@Example.com ", " Fees? ")
    assert details == ("Asha K", "+91 98765 43210", "asha@example.com", "Fees?") or (
        details.name,
        details.phone,
        details.email,
        details.question,
    ) == ("Asha K", "+91 98765 43210", "asha@example.com", "Fees?")


@pytest.mark.parametrize(
    ("name", "phone", "email"),
    [
        ("", "98765 43210", None),
        ("Asha", None, None),
        ("Asha", "call me", None),
        ("Asha", "12", None),
        ("Asha", None, "asha@"),
    ],
)
def test_a_lead_needs_a_name_and_a_way_to_reach_them(
    name: str, phone: str | None, email: str | None
) -> None:
    with pytest.raises(InvalidLeadError):
        clean_details(name, phone, email, None)


@pytest.mark.parametrize(
    "phone", ["+971 56 962 0202", "(020) 7946-0958", "9846012345", "+1.415.555.0100"]
)
def test_phone_numbers_from_any_country(phone: str) -> None:
    assert clean_details("Asha", phone, None, None).phone == phone


def test_the_owner_email_has_the_details_and_a_link() -> None:
    lead = Lead(
        uuid.uuid4(), uuid.uuid4(), None, "Asha", "+91 98765 43210", None, "Is there a hostel?",
        datetime.now(UTC), None,
    )  # fmt: skip
    subject, text = lead_email("Amrita Assistant", "amrita.edu", lead, "http://app.test/a/1/leads")
    assert subject == "New lead from Amrita Assistant: Asha"
    assert "Phone: +91 98765 43210" in text and "Email:" not in text
    assert "Question: Is there a hostel?" in text and "http://app.test/a/1/leads" in text
