"""Store unique lobby join attempt digests per session (AW-368)."""

import sqlalchemy as sa
from alembic import op

revision = "0008_lobby_join_attempt_digest"
down_revision = "0007_add_accusations_table"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "session_participants",
        sa.Column("lobby_join_attempt_digest", sa.Text(), nullable=True),
    )
    op.create_unique_constraint(
        "uq_session_participants_lobby_join_attempt",
        "session_participants",
        ["session_id", "lobby_join_attempt_digest"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_session_participants_lobby_join_attempt",
        "session_participants",
        type_="unique",
    )
    op.drop_column("session_participants", "lobby_join_attempt_digest")
