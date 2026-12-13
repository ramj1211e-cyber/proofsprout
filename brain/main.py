import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import psutil
from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_, text
from sqlalchemy.exc import IntegrityError

from . import learning
from . import service as svc
from .db import (
    Account,
    Archive,
    Edge,
    Entry,
    Event,
    Observation,
    Report,
    digest,
    initialize,
    now,
)
from .mcp_server import app as transport
from .mcp_server import lite, lite_app, mcp, read_app, reader
from .privacy import safe
from .protocol import Command, Feedback, Identifier, Record, Submission, Unit
from .service import (
    account,
    candidates,
    find,
    metrics,
    moderator,
    record,
    require,
    session,
)


@asynccontextmanager
async def lifespan(app):
    initialize()
    async with (
        mcp.session_manager.run(),
        reader.session_manager.run(),
        lite.session_manager.run(),
    ):
        yield


app = FastAPI(title="ProofSprout", version="0.2.0-alpha.1", lifespan=lifespan)
api = "/api/v1"


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {"detail": "Invalid request. Check the schema, lengths and consent fields."},
        422,
    )


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse({"detail": "Duplicate entry, account or feedback."}, 409)


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    if path.startswith(("/api/", "/mcp")):
        address = request.client.host if request.client else "unknown"
        if os.getenv("TRUST_EDGE") == "1":
            address = request.headers.get("x-proofsprout-ip", address)
        if not (
            address == "127.0.0.1" and os.getenv("TRUST_EDGE") == "1"
        ) and not svc.allow(address):
            metrics["limited"] += 1
            return JSONResponse(
                {"detail": "Retry next minute"}, 429, headers={"Retry-After": "60"}
            )
        metrics["mcp" if path.startswith("/mcp") else "api"] += 1
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            if not size.isdigit() or len(size) > 7 or int(size) > 262144:
                return JSONResponse(
                    {"detail": "Send a bounded body with Content-Length"}, 413
                )
        origin = request.headers.get("origin")
        if origin and origin not in {
            os.getenv("PUBLIC_URL", "").rstrip("/"),
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        }:
            return JSONResponse({"detail": "Invalid origin"}, 403)
    if path == "/mcp-lite":
        request.scope["path"] = "/mcp-lite/"
    if path == "/mcp-read":
        request.scope["path"] = "/mcp-read/"
    if path == "/mcp":
        request.scope["path"] = "/mcp/"
    try:
        response = await call_next(request)
    except Exception:
        metrics["errors"] += 1
        raise
    if response.status_code >= 400:
        metrics[str(response.status_code)] += 1
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    if path not in ("/docs", "/redoc", "/docs/oauth2-redirect"):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
    return response


@app.get("/")
def home():
    return FileResponse("site/index.html")


@app.get("/health")
def health(db=Depends(session)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get(api + "/stats")
def stats(db=Depends(session)):
    counts = dict(
        db.query(Report.kind, func.count())
        .join(Entry, Report.entry == Entry.id)
        .filter(
            Entry.public,
            Report.decision == "approved",
            Report.revision == Entry.revision,
        )
        .group_by(Report.kind)
    )
    return dict(
        published=db.query(Entry).filter_by(public=True).count(),
        contributors=db.query(Entry.author)
        .filter(Entry.public, Entry.author != "seed")
        .distinct()
        .count(),
        successes=counts.get("success", 0),
        failures=counts.get("failure", 0),
        searches=metrics["searches"],
    )


@app.get(api + "/search")
def search(
    q: str = Query("", max_length=200),
    language: str = "",
    framework: str = "",
    os: str = "",
    version: str = "",
    category: str = "",
    status: str = "",
    limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0, le=10000),
    db=Depends(session),
):
    filters = dict(
        language=language,
        framework=framework,
        os=os,
        version=version,
        category=category,
    )
    for v in [q, *filters.values(), status]:
        require(len(v) <= 200, 422, "Filter too long")
        safe(v)
    metrics["searches"] += 1
    rows = candidates(db, q.strip(), filters)
    if status:
        rows = [r for r in rows if r["status"] == status]
    return dict(items=rows[offset : offset + limit], total=len(rows))


@app.get(api + "/knowledge/{id}", response_model=Record)
def knowledge(id: Identifier, revision: int | None = None, db=Depends(session)):
    e = find(db, id)
    if revision is None or revision == e.revision:
        return record(db, e)
    old = db.get(Archive, (id, revision))
    require(old, 404, "Unknown revision")
    return {
        **old.data,
        "stale": True,
        "trust": 0,
        "status": "DEPRECATED",
        "related": [],
    }


def preview_hash(u, a):
    canonical = json.dumps(u.model_dump(), ensure_ascii=False, sort_keys=True)
    safe(canonical)
    require(len(canonical.encode()) < 50000, 413, "Unit too large")
    return digest(a.token + canonical)


@app.post(api + "/preview")
def preview(unit: Unit, a=Depends(account), db=Depends(session)):
    h = preview_hash(unit, a)
    matches = candidates(db, unit.title, {})
    return dict(
        digest=h,
        unit=unit,
        duplicates=[
            dict(id=r["id"], title=r["title"]) for r in matches[:5] if r["score"] >= 25
        ],
    )


@app.post(api + "/submit")
def submit(body: Submission, a=Depends(account), db=Depends(session)):
    require(
        secrets.compare_digest(preview_hash(body.unit, a), body.digest),
        409,
        "Preview this exact submission first",
    )
    e = Entry(author=a.id)
    e.assign(body.unit)
    db.add(e)
    db.flush()
    db.add(Event(actor=a.id, target=e.id, action="submit_with_rights_and_consent"))
    db.commit()
    return dict(id=e.id, status=e.state)


@app.get(api + "/diagnose", response_model=learning.Diagnosis)
def diagnose(
    q: str = Query(min_length=2, max_length=200),
    language: str = Query("", max_length=60),
    framework: str = Query("", max_length=60),
    os: str = Query("", max_length=60),
    version: str = Query("", max_length=60),
    db=Depends(session),
):
    metrics["diagnoses"] += 1
    return learning.diagnose(
        db, q, language=language, framework=framework, os=os, version=version
    )


@app.get(api + "/evolution", response_model=learning.Evolution)
def evolution(db=Depends(session)):
    return learning.evolution(db)


@app.post(api + "/feedback")
def feedback(body: Feedback, a=Depends(account), db=Depends(session)):
    env = {k: getattr(body, k) for k in learning.LABELS if getattr(body, k)}
    for value in [body.detail, body.attempt, *env.values()]:
        safe(value)
    require(
        not body.attempt or body.kind == "failure",
        422,
        "Only failures have attempted fixes",
    )
    e = find(db, body.id, True)
    require(e.public, 404, "Knowledge unavailable")
    require(
        body.revision is None or body.revision == e.revision,
        409,
        "Review the current revision first",
    )
    require(a.id != e.author or body.kind == "security")
    if body.kind in ("failure", "success"):
        require(
            not db.query(Report)
            .filter_by(entry=e.id, revision=e.revision, actor=a.id)
            .filter(
                Report.kind.in_(["success", "failure"]), Report.decision != "closed"
            )
            .first(),
            409,
            "Already reported this outcome",
        )
    report = Report(
        entry=e.id, revision=e.revision, actor=a.id, kind=body.kind, detail=body.detail
    )
    db.add(report)
    db.flush()
    db.add(Observation(report_id=report.id, environment=env, attempt=body.attempt))
    db.add(Event(actor=a.id, target=e.id, action="report_" + body.kind))
    db.commit()
    return dict(status="pending")


@app.get(api + "/admin")
def dashboard(a=Depends(moderator), db=Depends(session)):
    backup = Path("/backup-status/latest")
    return dict(
        pending=[
            record(db, e)
            for e in db.query(Entry)
            .filter_by(public=False, state="UNVERIFIED")
            .limit(100)
        ],
        reports=[
            dict(
                id=r.id,
                kind=r.kind,
                detail=r.detail,
                knowledge_id=r.entry,
                environment=info.environment if info else {},
                attempt=info.attempt if info else "",
                revision=r.revision,
            )
            for r, info in db.query(Report, Observation)
            .outerjoin(Observation, Observation.report_id == Report.id)
            .filter(Report.decision == "pending")
            .limit(100)
        ],
        users=[
            dict(id=u.id, name=u.name, role=u.role)
            for u in db.query(Account).limit(500)
        ]
        if a.role == "admin"
        else [],
        audit=[
            dict(action=v.action, target=v.target, created_at=v.created_at)
            for v in db.query(Event).order_by(Event.created_at.desc()).limit(100)
        ],
        metrics={
            **metrics,
            "rate_limit": svc.limit,
            "entries": db.query(Entry).count(),
            "cpu_percent": psutil.cpu_percent(),
            "memory_percent": psutil.virtual_memory().percent,
            "backup": backup.read_text()[:40] if backup.exists() else "unknown",
            "database": db.bind.dialect.name,
        },
    )


@app.post(api + "/admin")
def manage(c: Command, a=Depends(moderator), db=Depends(session)):
    action, id, value = c.action, c.id, c.value
    result = {"status": "ok"}
    if action in ("role", "create_user", "limit", "delete", "revise", "verify"):
        require(a.role == "admin")
    if action in ("role", "create_user"):
        require(
            value in ("contributor", "moderator", "admin", "disabled"),
            422,
            "Invalid role",
        )
        if action == "create_user":
            safe(id)
            token = "ps_live_" + secrets.token_urlsafe(32)
            db.add(Account(name=id, role=value, token=digest(token)))
            result["token"] = token
        else:
            u = db.get(Account, id)
            require(u and id not in ("owner", "seed", a.id))
            u.role = value
    elif action == "limit":
        require(
            value.isdigit() and len(value) <= 5 and 10 <= int(value) <= 10000,
            422,
            "Use 10 to 10000",
        )
        svc.limit = int(value)
    elif action in ("resolve", "approve"):
        r = db.get(Report, id, with_for_update=True)
        require(r and r.decision == "pending", 404, "Report unavailable")
        if action == "approve":
            require(
                r.actor != a.id
                and r.kind != "security"
                and find(db, r.entry).revision == r.revision
                and find(db, r.entry).author != a.id
            )
            r.decision = "approved"
        else:
            r.decision = "closed"
    else:
        e = find(db, id, True)
        require(e.author != a.id or action == "delete")
        if action == "delete":
            db.query(Observation).filter(
                Observation.report_id.in_(db.query(Report.id).filter_by(entry=id))
            ).delete(synchronize_session=False)
            for model in (Report, Archive):
                db.query(model).filter_by(entry=id).delete()
            db.query(Edge).filter(or_(Edge.src == id, Edge.dst == id)).delete()
            db.delete(e)
        elif action in ("publish", "reject"):
            require(not e.public and e.state == "UNVERIFIED", 409, "Not pending")
            e.public = action == "publish"
            if not e.public:
                e.state = "REJECTED"
        else:
            require(e.public, 409, "Publish first")
            if action == "revise":
                require(c.unit, 422, "Provide corrected unit")
                preview_hash(c.unit, a)
                db.add(
                    Archive(
                        entry=id, revision=e.revision, data=record(db, e).model_dump()
                    )
                )
                e.revision += 1
                e.updated = now()
                e.assign(c.unit)
                e.proof = ""
                e.state = "UNVERIFIED"
                e.author = a.id
            elif action in ("alternative", "merge"):
                require(id != value and find(db, value))
                db.add(
                    Edge(
                        src=id,
                        dst=value,
                        relation="alternative"
                        if action == "alternative"
                        else "replaced_by",
                    )
                )
                db.add(
                    Edge(
                        src=value,
                        dst=id,
                        relation="alternative"
                        if action == "alternative"
                        else "supersedes",
                    )
                )
                if action == "merge":
                    e.state = "DEPRECATED"
            else:
                e.state = {
                    "verify": "MAINTAINER_VERIFIED",
                    "deprecate": "DEPRECATED",
                    "dispute": "DISPUTED",
                }[action]
    db.add(Event(actor=a.id, target=id, action=action))
    db.commit()
    return result


app.mount("/mcp-lite", lite_app)
app.mount("/mcp-read", read_app)
app.mount("/site", StaticFiles(directory="site"))
app.mount("/mcp", transport)
