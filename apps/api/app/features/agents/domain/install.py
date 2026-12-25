"""The one line an owner pastes before </body>, and the email for their developer."""

import uuid


def install_snippet(widget_url: str, api_url: str, agent_id: uuid.UUID) -> str:
    return (
        f'<script src="{widget_url}" data-agent="{agent_id}" data-api="{api_url}" defer></script>'
    )


def install_email(agent_name: str, site_host: str, snippet: str) -> tuple[str, str]:
    """(subject, text)"""
    text = "\n".join([
        f"Please add the {agent_name} chat assistant to {site_host}.",
        "",
        "Paste this one line just before </body> on every page (or in the site's",
        "footer settings in WordPress, Shopify, Wix or Webflow):",
        "",
        snippet,
        "",
        "That's all: the chat button appears at the bottom right of the site.",
    ])  # fmt: skip
    return f"Add the {agent_name} chat assistant to {site_host}", text
