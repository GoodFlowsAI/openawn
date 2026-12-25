"""Leads: visitors who left their details when the agent wasn't sure.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-25
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # conversation_id points at the chat it came from, without a foreign key: the
    # leads feature doesn't depend on the chat tables. emailed_at is set once the
    # owner has been told.
    op.execute("""
        CREATE TABLE leads (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id        uuid NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
            conversation_id uuid,
            visitor_id      text NOT NULL,
            name            text NOT NULL,
            phone           text,
            email           text,
            question        text,
            created_at      timestamptz NOT NULL DEFAULT now(),
            emailed_at      timestamptz,
            CHECK (phone IS NOT NULL OR email IS NOT NULL)
        )
    """)
    op.execute("CREATE INDEX leads_agent_idx ON leads (agent_id, created_at)")
    op.execute("CREATE INDEX leads_visitor_idx ON leads (visitor_id, created_at)")


def downgrade() -> None:
    op.execute("DROP TABLE leads")
