"""The email that tells an owner about a new lead."""

from app.features.leads.domain.lead import Lead


def lead_email(agent_name: str, site_host: str, lead: Lead, leads_url: str) -> tuple[str, str]:
    """(subject, text)"""
    lines = [
        f"Someone on {site_host} asked a question your agent wasn't sure about,",
        "and left their details so you can get back to them.",
        "",
        f"Name: {lead.name}",
    ]
    if lead.phone:
        lines.append(f"Phone: {lead.phone}")
    if lead.email:
        lines.append(f"Email: {lead.email}")
    if lead.question:
        lines.append(f"Question: {lead.question}")
    lines += ["", f"All your leads: {leads_url}"]
    return f"New lead from {agent_name}: {lead.name}", "\n".join(lines)
