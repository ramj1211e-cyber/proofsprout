import hashlib
import json
import os
import secrets
from datetime import UTC, datetime
from pathlib import Path

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from .protocol import Unit
from .search import document, embed


def now():
    return datetime.now(UTC).isoformat()


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def uid():
    return secrets.token_hex(12)


url = os.getenv("DATABASE_URL", "sqlite:///proofsprout.db")
pg = url.startswith("postgresql")
engine = create_engine(
    url,
    pool_pre_ping=True,
    hide_parameters=True,
    **({"connect_args": {"options": "-c statement_timeout=5000"}} if pg else {}),
)
Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


class Account(Base):
    __tablename__ = "accounts"
    id = Column(String, primary_key=True, default=uid)
    name = Column(String, unique=True)
    role = Column(String)
    token = Column(String, unique=True)


class Entry(Base):
    __tablename__ = "entries"
    id = Column(String, primary_key=True, default=uid)
    author = Column(String, index=True)
    data = Column(JSON)
    state = Column(String, index=True, default="UNVERIFIED")
    public = Column(Boolean, index=True, default=False)
    created = Column(String, default=now)
    updated = Column(String, default=now)
    revision = Column(Integer, default=1)
    fingerprint = Column(String, unique=True)
    body = Column(String)
    vector = Column(Vector(384) if pg else JSON)
    proof = Column(String, default="")

    def assign(self, u):
        self.data = u.model_dump()
        self.body = document(self.data)
        self.vector = embed(self.body)
        self.fingerprint = digest(
            " ".join((u.problem + " " + u.solution).lower().split())
        )


class Report(Base):
    __tablename__ = "reports"
    id = Column(String, primary_key=True, default=uid)
    entry = Column(String, index=True)
    revision = Column(Integer)
    actor = Column(String)
    kind = Column(String)
    detail = Column(String)
    decision = Column(String, default="pending", index=True)
    __table_args__ = (UniqueConstraint("entry", "revision", "actor", "kind"),)


class Observation(Base):
    __tablename__ = "observations"
    report_id = Column(
        String, ForeignKey("reports.id", ondelete="CASCADE"), primary_key=True
    )
    environment = Column(JSON, nullable=False)
    attempt = Column(String, nullable=False)


class Archive(Base):
    __tablename__ = "archives"
    entry = Column(String, primary_key=True)
    revision = Column(Integer, primary_key=True)
    data = Column(JSON)


class Edge(Base):
    __tablename__ = "edges"
    src = Column(String, primary_key=True)
    dst = Column(String, primary_key=True)
    relation = Column(String, primary_key=True)


class Event(Base):
    __tablename__ = "events"
    id = Column(String, primary_key=True, default=uid)
    actor = Column(String)
    target = Column(String)
    action = Column(String)
    created_at = Column(String, default=now, index=True)


def initialize():
    if not pg:
        Base.metadata.create_all(engine)
    with Session.begin() as s:
        if not s.get(Account, "seed"):
            s.add(Account(id="seed", name="seed", role="disabled"))
            for row in json.loads(
                Path("knowledge/seed.json").read_text(encoding="utf8")
            ):
                proof = row.pop("proof", "")
                e = Entry(
                    id=row.pop("id"),
                    author="seed",
                    public=True,
                    proof=proof,
                    state="TEST_VERIFIED" if proof else "UNVERIFIED",
                )
                e.assign(Unit(**row))
                s.add(e)
        if not s.get(Account, "owner"):
            token = os.getenv("ADMIN_TOKEN", "")
            if token:
                if len(token) < 32:
                    raise ValueError("ADMIN_TOKEN requires at least 32 characters")
                s.add(
                    Account(id="owner", name="owner", role="admin", token=digest(token))
                )
