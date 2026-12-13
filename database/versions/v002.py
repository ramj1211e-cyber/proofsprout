"""Version-scoped feedback context, optional for existing records."""

from alembic import op

from brain.db import Observation

revision = "002"
down_revision = "001"


def upgrade():
    Observation.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    Observation.__table__.drop(op.get_bind(), checkfirst=True)
