import os
import threading
import time
from collections import Counter
from datetime import UTC, datetime

from fastapi import Depends, Header, HTTPException
from sqlalchemy import func, text

from .db import Account, Edge, Entry, Observation, Report, Session, digest
from .protocol import Record
from .search import embed, rank

metrics = Counter()
lock = threading.Lock()
buckets = {}
limit = int(os.getenv("RATE_LIMIT", "180"))


def allow(address):
    with lock:
        minute = int(time.monotonic() // 60)
        if buckets.get(None) != minute:
            buckets.clear()
            buckets[None] = minute
        if len(buckets) > 20000:
            return False
        buckets[address] = buckets.get(address, 0) + 1
        return buckets[address] <= limit


def require(condition, code=403, message="Insufficient privileges"):
    if not condition:
        raise HTTPException(code, message)


def session():
    with Session() as db:
        yield db


def account(authorization: str = Header(""), db=Depends(session)):
    require(authorization.startswith("Bearer "), 401, "Bearer token required")
    a = db.query(Account).filter_by(token=digest(authorization[7:])).first()
    require(a and a.role != "disabled", 401, "Invalid or disabled token")
    return a


def moderator(a=Depends(account)):
    require(a.role in ("admin", "moderator"))
    return a


def find(db, id, private=False):
    e = db.get(Entry, id, with_for_update=private)
    require(e and (private or e.public), 404, "Knowledge unavailable")
    return e


def accepted(db, e):
    return (
        db.query(Report)
        .filter_by(entry=e.id, revision=e.revision, decision="approved")
        .all()
    )


def summary(e, reports):
    totals = Counter(r.kind for r in reports)
    ok, bad = totals["success"], totals["failure"]
    age = (datetime.now(UTC) - datetime.fromisoformat(e.updated)).days
    state = e.state
    if state == "UNVERIFIED" and totals["verification"] >= 2:
        state = "COMMUNITY_VERIFIED"
    if bad >= 2 and bad >= ok and state != "DEPRECATED":
        state = "DISPUTED"
    stale = bool(age > 365 or totals["outdated"] or state in ("DEPRECATED", "DISPUTED"))
    trust = {
        "COMMUNITY_VERIFIED": 55,
        "TEST_VERIFIED": 65,
        "MAINTAINER_VERIFIED": 75,
    }.get(state, 10)
    trust = max(0, min(100, trust + min(15, ok * 3) - bad * 10 - 30 * stale))
    return dict(
        id=e.id,
        status=state,
        revision=e.revision,
        trust=trust,
        stale=stale,
        successes=ok,
        failures_count=bad,
    )


def record(db, e):
    reports = accepted(db, e)
    evidence = [dict(kind="test", detail=e.proof)] if e.proof else []
    evidence.extend(dict(kind=r.kind, detail=r.detail) for r in reports[:30])
    related = []
    for edge in db.query(Edge).filter(Edge.src == e.id).limit(30):
        dest = db.get(Entry, edge.dst)
        if dest and dest.public:
            related.append(
                dict(id=dest.id, title=dest.data["title"], relation=edge.relation)
            )
    content = dict(e.data)
    avoid = []
    for r in reports:
        if r.kind == "failure":
            note = db.get(Observation, r.id)
            labels = " / ".join(note.environment.values()) if note else ""
            approach = note.attempt if note and note.attempt else r.detail
            avoid.append((f"[{labels or 'Context unspecified'}] " + approach)[:1000])
    content["failures"] = list(dict.fromkeys(avoid + e.data["failures"]))[:20]
    return Record(
        **content,
        **summary(e, reports),
        created_at=e.created,
        updated_at=e.updated,
        evidence=evidence,
        related=related,
        history=list(range(1, e.revision + 1)),
    )


def candidates(db, q, filters):
    query = db.query(Entry).filter_by(public=True)
    for k, v in filters.items():
        if v:
            query = query.filter(func.lower(Entry.data[k].as_string()) == v.lower())
    vec = embed(q)
    if db.bind.dialect.name == "postgresql" and q:
        lexical = (
            query.filter(
                text("to_tsvector('simple',body) @@ plainto_tsquery('simple',:term)")
            )
            .params(term=q)
            .limit(250)
            .all()
        )
        nearest = query.order_by(Entry.vector.cosine_distance(vec)).limit(150).all()
        entries = list(dict.fromkeys(lexical + nearest))
    else:
        entries = query.order_by(Entry.updated.desc(), Entry.id).limit(1000).all()
    results = []
    by_id = {}
    if entries:
        for report in db.query(Report).filter(
            Report.entry.in_([e.id for e in entries]), Report.decision == "approved"
        ):
            by_id.setdefault((report.entry, report.revision), []).append(report)
    for e in entries:
        score = rank(q, e, vec) if q else 0
        if q and score < 6:
            continue
        row = summary(e, by_id.get((e.id, e.revision), []))
        row.update(
            {
                k: e.data[k][:350]
                for k in (
                    "title",
                    "language",
                    "framework",
                    "problem",
                    "version",
                    "category",
                    "os",
                )
            }
        )
        row["score"] = round(score + row["trust"] / 12 - 15 * row["stale"], 2)
        results.append(row)
    return sorted(results, key=lambda x: (-x["score"], x["id"]))
