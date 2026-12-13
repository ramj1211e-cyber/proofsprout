"""Initial knowledge store."""

from alembic import op

from brain.db import Base

revision = "001"
down_revision = None


def upgrade():
    Base.metadata.create_all(op.get_bind())
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            "CREATE INDEX entry_words ON entries USING gin (to_tsvector('simple',body))"
        )
        op.execute(
            "CREATE INDEX entry_vector ON entries USING hnsw (vector vector_cosine_ops)"
        )


def downgrade():
    Base.metadata.drop_all(op.get_bind())
