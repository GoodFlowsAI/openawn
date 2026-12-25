"""What the import needs to know about the agent it imports for."""

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class AgentSite:
    agent_id: uuid.UUID
    site_url: str
    page_limit: int
    embedding_model: str  # for example "voyage-4/1024"


class UnknownAgentError(LookupError):
    pass
