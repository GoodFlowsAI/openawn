"""Agent settings the owner can change, and when the widget was first seen live.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-25
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # color and greeting stay NULL until set: the widget then uses its defaults
    # (lime, "Hi! Ask me anything about ..."). live_at: the first time the widget
    # loaded on the agent's own site.
    op.execute("""
        ALTER TABLE agents
            ADD COLUMN color text CHECK (color ~ '^#[0-9A-F]{6}$'),
            ADD COLUMN greeting text,
            ADD COLUMN position text NOT NULL DEFAULT 'right' CHECK (position IN ('right', 'left')),
            ADD COLUMN starter_questions jsonb NOT NULL DEFAULT '[]',
            ADD COLUMN live_at timestamptz
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE agents
            DROP COLUMN color, DROP COLUMN greeting, DROP COLUMN position,
            DROP COLUMN starter_questions, DROP COLUMN live_at
    """)
