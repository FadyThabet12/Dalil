"""initial schema (no document-upload tables)"""
import sqlalchemy as sa
from alembic import op

revision, down_revision = "0001", None
ts = lambda: sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now())


def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(254), nullable=False), sa.Column("full_name", sa.String(100), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", sa.String(20), nullable=False), ts())
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("conversations", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False), ts(),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()))
    op.create_index("ix_conversations_user_id", "conversations", ["user_id"])
    op.create_table("messages", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("conversation_id", sa.Integer, sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(10), nullable=False), sa.Column("content", sa.Text, nullable=False),
        sa.Column("insufficient_evidence", sa.Boolean, nullable=False), sa.Column("meta", sa.JSON), ts())
    op.create_index("ix_messages_conversation_id", "messages", ["conversation_id"])
    op.create_table("retrieved_sources", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("message_id", sa.Integer, sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("passage_id", sa.String(200), nullable=False), sa.Column("rank", sa.Integer, nullable=False),
        sa.Column("score", sa.Float, nullable=False), sa.Column("cited", sa.Boolean, nullable=False),
        sa.Column("text", sa.Text, nullable=False), sa.Column("title", sa.String(500)), sa.Column("meta", sa.JSON))
    op.create_index("ix_retrieved_sources_message_id", "retrieved_sources", ["message_id"])
    op.create_index("ix_retrieved_sources_passage_id", "retrieved_sources", ["passage_id"])
    op.create_table("user_feedback", sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("message_id", sa.Integer, sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer, nullable=False), sa.Column("comment", sa.Text), ts(),
        sa.UniqueConstraint("message_id", "user_id"))
    op.create_index("ix_user_feedback_message_id", "user_feedback", ["message_id"])


def downgrade():
    for t in ("user_feedback", "retrieved_sources", "messages", "conversations", "users"):
        op.drop_table(t)
