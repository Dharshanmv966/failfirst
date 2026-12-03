"""Create initial repository, run and snapshot schema."""
import sqlalchemy as sa
from alembic import op

revision = "initial"
down_revision = None


def upgrade():
    op.create_table("repositories", sa.Column("name", sa.String(201), primary_key=True),
                    sa.Column("token_digest", sa.String(64), nullable=False),
                    sa.Column("window", sa.BigInteger, nullable=False, server_default="0"),
                    sa.Column("requests", sa.Integer, nullable=False, server_default="0"))
    op.create_table("runs", sa.Column("id", sa.String(32), primary_key=True),
                    sa.Column("repo", sa.String(201), sa.ForeignKey("repositories.name"), nullable=False),
                    sa.Column("commit_sha", sa.String(64), nullable=False),
                    sa.Column("ci_run_id", sa.String(200), nullable=False),
                    sa.Column("delivery_key", sa.String(200), nullable=False),
                    sa.Column("digest", sa.String(64), nullable=False), sa.Column("outcomes", sa.JSON, nullable=False),
                    sa.Column("collected", sa.Integer, nullable=False), sa.Column("original_first", sa.Integer),
                    sa.Column("prioritized_first", sa.Integer), sa.UniqueConstraint("repo", "commit_sha", "ci_run_id"),
                    sa.UniqueConstraint("repo", "delivery_key"))
    op.create_index("ix_runs_repo_ranks", "runs", ["repo", "original_first", "prioritized_first"])
    op.create_table("snapshots", sa.Column("repo", sa.String(201), sa.ForeignKey("repositories.name"), primary_key=True),
                    sa.Column("commit_sha", sa.String(64), primary_key=True), sa.Column("digest", sa.String(64), nullable=False))


def downgrade():
    op.drop_table("snapshots")
    op.drop_table("runs")
    op.drop_table("repositories")
