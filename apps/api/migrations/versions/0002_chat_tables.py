"""Chat tables: conversations and their messages.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-25
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # One visitor's chat with one agent. visitor_id is the random id the widget
    # keeps in the browser; ip_hash is a hash of the IP, never the IP itself.
    op.execute("""
        CREATE TABLE conversations (
            id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            agent_id        uuid NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
            visitor_id      text NOT NULL,
            ip_hash         text NOT NULL,
            created_at      timestamptz NOT NULL DEFAULT now(),
            last_message_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX conversations_agent_idx ON conversations (agent_id, last_message_at)")
    op.execute("CREATE INDEX conversations_visitor_idx ON conversations (visitor_id)")
    op.execute("CREATE INDEX conversations_ip_idx ON conversations (ip_hash)")

    # Every question and answer. agent_id is copied from the conversation so the
    # hourly limits count without a join. sources: [{"url": ..., "title": ...}].
    op.execute("""
        CREATE TABLE messages (
            id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            conversation_id uuid NOT NULL REFERENCES conversations (id) ON DELETE CASCADE,
            agent_id        uuid NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
            role            text NOT NULL CHECK (role IN ('user', 'assistant')),
            content         text NOT NULL,
            sources         jsonb NOT NULL DEFAULT '[]',
            not_sure        boolean NOT NULL DEFAULT false,
            created_at      timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX messages_conversation_idx ON messages (conversation_id, id)")
    op.execute("CREATE INDEX messages_agent_recent_idx ON messages (agent_id, created_at)")


def downgrade() -> None:
    op.execute("DROP TABLE messages")
    op.execute("DROP TABLE conversations")
