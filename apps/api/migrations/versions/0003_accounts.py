"""Accounts: users, their sign-in sessions and email sign-in links; agents get an owner.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-25
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # One row per owner. Sign-in is Google or a one-time email link: no passwords.
    op.execute("""
        CREATE TABLE users (
            id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            email      text NOT NULL UNIQUE,
            name       text,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    # A signed-in browser. Only a hash of the cookie's token is stored.
    op.execute("""
        CREATE TABLE sessions (
            token_hash text PRIMARY KEY,
            user_id    uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL
        )
    """)
    op.execute("CREATE INDEX sessions_user_idx ON sessions (user_id)")
    # One-time sign-in links sent by email. Only a hash of the token is stored.
    op.execute("""
        CREATE TABLE login_links (
            token_hash text PRIMARY KEY,
            email      text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL,
            used_at    timestamptz
        )
    """)
    op.execute("CREATE INDEX login_links_email_idx ON login_links (email, created_at)")
    # Agents are made without an account and claimed at install (docs/design.md).
    op.execute(
        "ALTER TABLE agents ADD COLUMN owner_id uuid REFERENCES users (id) ON DELETE SET NULL"
    )
    op.execute("CREATE INDEX agents_owner_idx ON agents (owner_id)")


def downgrade() -> None:
    op.execute("ALTER TABLE agents DROP COLUMN owner_id")
    op.execute("DROP TABLE login_links")
    op.execute("DROP TABLE sessions")
    op.execute("DROP TABLE users")
