"""Database schema shared by the service and the offline token provisioner."""
import os
from sqlalchemy import (JSON, BigInteger, Column, ForeignKey, Index, Integer, MetaData,
                        String, Table, UniqueConstraint, create_engine)

metadata = MetaData()
repos = Table("repositories", metadata,
              Column("name", String(201), primary_key=True),
              Column("token_digest", String(64), nullable=False),
              Column("window", BigInteger, nullable=False, server_default="0"),
              Column("requests", Integer, nullable=False, server_default="0"))
runs = Table("runs", metadata,
             Column("id", String(32), primary_key=True),
             Column("repo", ForeignKey("repositories.name"), nullable=False),
             Column("commit_sha", String(64), nullable=False),
             Column("ci_run_id", String(200), nullable=False),
             Column("delivery_key", String(200), nullable=False),
             Column("digest", String(64), nullable=False),
             Column("outcomes", JSON, nullable=False),
             Column("collected", Integer, nullable=False),
             Column("original_first", Integer), Column("prioritized_first", Integer),
             UniqueConstraint("repo", "commit_sha", "ci_run_id"),
             UniqueConstraint("repo", "delivery_key"))
Index("ix_runs_repo_ranks", runs.c.repo, runs.c.original_first, runs.c.prioritized_first)
snapshots = Table("snapshots", metadata,
                  Column("repo", ForeignKey("repositories.name"), primary_key=True),
                  Column("commit_sha", String(64), primary_key=True),
                  Column("digest", String(64), nullable=False))


def database():
    return create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
