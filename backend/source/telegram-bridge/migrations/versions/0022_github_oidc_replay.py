"""Persist one-time GitHub OIDC token identifiers for replay prevention.

Revision ID: 0022
Revises: 0021
"""
import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "github_oidc_token_replays",
        sa.Column("jti", sa.String(length=128), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("repository_id", sa.String(length=32), nullable=False),
        sa.Column("repository_owner_id", sa.String(length=32), nullable=False),
        sa.Column("workflow_ref", sa.String(length=512), nullable=False),
        sa.Column("event_name", sa.String(length=32), nullable=False),
    )
    op.create_index(
        "ix_github_oidc_token_replays_expires_at",
        "github_oidc_token_replays",
        ["expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_github_oidc_token_replays_expires_at", table_name="github_oidc_token_replays")
    op.drop_table("github_oidc_token_replays")
