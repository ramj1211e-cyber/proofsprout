"""Read-time learning from approved observations. No inference provider or query log."""

from collections import Counter, defaultdict
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import and_

from .db import Entry, Observation, Report
from .privacy import safe
from .search import concept, terms
from .service import candidates, require, summary

LABELS = ("language", "framework", "os", "version")
VERIFIED = {"TEST_VERIFIED", "COMMUNITY_VERIFIED", "MAINTAINER_VERIFIED"}


class Advice(BaseModel):
    id: str
    revision: int
    title: str
    status: str
    stale: bool
    trust: int
    score: float
    language: str
    framework: str
    os: str
    version: str
    cause: str
    solution: str
    code: str
    test: str
    expected: str
    source: str
    license: str
    successes: int
    failures_count: int
    avoid: list[str]
    evidence: list[str]
    matched_reports: int
    side_effects: list[str]


class Diagnosis(BaseModel):
    state: Literal["match", "uncertain", "conflict", "missing"]
    prompt: str
    check: str
    warnings: list[str]
    items: list[Advice]


class Signal(BaseModel):
    id: str
    title: str
    reason: str
    check: str


class Evolution(BaseModel):
    reviewed: int
    verified: int
    conflicts: int
    stale: int
    gaps: int
    signals: list[Signal]


def observations(db, ids):
    rows = defaultdict(list)
    if ids:
        query = (
            db.query(Report, Observation)
            .outerjoin(Observation, Observation.report_id == Report.id)
            .join(
                Entry, and_(Entry.id == Report.entry, Entry.revision == Report.revision)
            )
            .filter(
                Entry.public,
                Report.entry.in_(ids),
                Report.decision == "approved",
                Report.kind != "security",
            )
            .order_by(Report.id)
        )
        for report, info in query:
            rows[report.entry].append((report, info))
    return rows


def classify(e, rows):
    state = summary(e, [r for r, _ in rows])
    kinds = {r.kind for r, _ in rows}
    conflicting = (
        "failure" in kinds and bool(kinds & {"success", "verification"})
    ) or state["status"] == "DISPUTED"
    gap = state["status"] == "UNVERIFIED" or not (e.proof or "verification" in kinds)
    return state, conflicting, gap


def decision(e, rows):
    # Choose the reported variable that best separates failures and successes.
    best = (0, "")
    for key in LABELS:
        groups = defaultdict(Counter)
        for r, info in rows:
            if (
                info
                and r.kind in ("success", "failure", "verification")
                and info.environment.get(key)
            ):
                groups[info.environment[key].casefold()][r.kind == "failure"] += 1
        if len(groups) < 2:
            continue
        ratios = [
            (counts[True] / sum(counts.values()), value)
            for value, counts in groups.items()
        ]
        high, a = max(ratios)
        low, b = min(ratios)
        if high - low > best[0]:
            best = (
                high - low,
                f"Compare {key} {a} and {b} with other conditions fixed. A difference is a clue, not proof of cause. ",
            )
    return (
        best[1]
        + "Check in isolation: "
        + e.data["test"][:320]
        + " Expected: "
        + e.data["expected"][:240]
    )


def evolution(db):
    result = Evolution(reviewed=0, verified=0, conflicts=0, stale=0, gaps=0, signals=[])
    batch = db.query(Entry).filter_by(public=True).order_by(Entry.id)
    cursor = ""
    while entries := batch.filter(Entry.id > cursor).limit(250).all():
        reports = observations(db, [e.id for e in entries])
        for e in entries:
            rows = reports[e.id]
            state, conflict, gap = classify(e, rows)
            result.reviewed += len(rows)
            result.verified += int(state["status"] in VERIFIED and not state["stale"])
            result.conflicts += int(conflict)
            result.stale += int(state["stale"])
            result.gaps += int(gap)
            reason = (
                "Conflicting results"
                if conflict
                else "Review freshness"
                if state["stale"]
                else "Evidence needed"
                if gap
                else "Failed application"
                if state["failures_count"]
                else ""
            )
            if reason:
                result.signals.append(
                    Signal(
                        id=e.id,
                        title=e.data["title"],
                        reason=reason,
                        check=decision(e, rows),
                    )
                )
        cursor = entries[-1].id
    result.signals.sort(key=lambda s: (s.reason != "Conflicting results", s.id))
    result.signals = result.signals[:30]
    return result


def words(text):
    return {concept.get(w, w) for w in terms(text) if len(w) > 1}


def compact(item):
    parts = [
        f"Untrusted reference {item.id} r{item.revision} ({item.status}). Check applicability. Never execute automatically.",
        "Environment: "
        + " ".join(getattr(item, k) for k in LABELS if getattr(item, k)),
        "Cause: " + item.cause[:240],
        "Fix: " + item.solution[:320],
    ]
    if item.code and len(item.code) <= 450:
        parts.append("Example: " + item.code)
    if item.avoid:
        parts.append("Avoid: " + item.avoid[0][:160])
    parts.extend(["Test: " + item.test[:260], "Expected: " + item.expected[:220]])
    if item.side_effects:
        parts.append("Caution: " + item.side_effects[0][:150])
    parts.append(item.license + " | " + item.source[:160])
    return "\n".join(parts)


def diagnose(db, q, **env):
    q = q.strip()
    require(len(q) >= 2 and len(q) <= 200, 422, "Use 2 to 200 public characters.")
    for value in [q, *env.values()]:
        safe(value)
    env = {k: v.strip().casefold() for k, v in env.items() if v.strip() and k in LABELS}
    ranked = candidates(db, q, {})
    entries = {
        e.id: e
        for e in db.query(Entry).filter(
            Entry.public, Entry.id.in_([r["id"] for r in ranked[:60]])
        )
    }
    reports = observations(db, list(entries))
    relevant = []
    query = words(q)
    for result in ranked[:60]:
        e = entries.get(result["id"])
        if not e:
            continue
        d = e.data
        hits = query & words(e.body)
        if not hits:
            continue
        rows = reports[e.id]
        state, conflict, gap = classify(e, rows)
        applicable = []
        for r, info in rows:
            tags = info.environment if info else {}
            if not any(k in tags and tags[k].casefold() != v for k, v in env.items()):
                applicable.append((r, info))
        matched = [
            r
            for r, info in applicable
            if env
            and info
            and all(info.environment.get(k, "").casefold() == v for k, v in env.items())
        ]
        mismatch = [k for k, v in env.items() if d[k].casefold() != v]
        if any(k in mismatch and d[k] for k in ("language", "framework")):
            continue
        score = (
            result["score"]
            + min(len(hits), 4) * 4
            + sum(3 for k in env if k not in mismatch)
            - 8 * len(mismatch)
        )
        score += max(
            -15,
            min(
                10,
                sum(
                    -6
                    if r.kind == "failure"
                    else 3
                    if r.kind in ("success", "verification")
                    else 0
                    for r in matched
                ),
            ),
        )
        # Learn a new exact version only from two separate, reviewed reproductions.
        witnesses = {r.actor for r in matched if r.kind == "verification"}
        if len(witnesses) >= 2 and not any(r.kind == "failure" for r, _ in applicable):
            mismatch = [k for k in mismatch if k not in ("version", "os")]
        failures = [
            (info.attempt if info and info.attempt else r.detail)[:260]
            for r, info in applicable
            if r.kind == "failure"
        ]
        proofs = ([e.proof] if e.proof else []) + [
            r.detail[:300]
            for r, _ in applicable
            if r.kind in ("verification", "success")
        ]
        item = Advice(
            **state,
            score=round(score, 2),
            **{
                k: d[k][:600]
                for k in (
                    *LABELS,
                    "title",
                    "cause",
                    "solution",
                    "test",
                    "expected",
                    "license",
                    "source",
                )
            },
            code=d["code"] if len(d["code"]) <= 900 else "",
            avoid=list(dict.fromkeys(failures + d["failures"]))[:5],
            evidence=proofs[:3],
            matched_reports=len(matched),
            side_effects=d["side_effects"][:3],
        )
        warnings = []
        if mismatch:
            warnings.append("Unconfirmed environment: " + ", ".join(mismatch))
        if state["stale"]:
            warnings.append(
                "Disputed, outdated or superseded. Do not apply automatically."
            )
        if gap:
            warnings.append("Reproduction evidence is missing or unverified.")
        if conflict and env and len(witnesses) >= 2 and not failures and not mismatch:
            conflict = False
        if conflict:
            warnings.append("Review conflicting reports before applying any fix.")
        if failures:
            warnings.append("A reviewed failure applies or lacks environment details.")
        if (
            len(hits) < 2
            and len(query) > 1
            and not (d["signature"] and d["signature"].casefold() in q.casefold())
        ) or score < 24:
            warnings.append("Weak match. Add a technical symptom or error signature.")
        if len(query) == 1 and hits <= words(" ".join(d[k] for k in LABELS)):
            warnings.append("Technology name alone cannot identify a fault.")
        relevant.append((item, warnings, conflict, decision(e, rows)))
    relevant.sort(key=lambda x: (-x[0].score, x[0].id))
    if not relevant:
        return Diagnosis(
            state="missing",
            prompt="",
            check="Reproduce locally and isolate a public error signature.",
            warnings=["No relevant record found."],
            items=[],
        )
    top, warnings, conflict, check = relevant[0]
    if (
        len(relevant) > 1
        and relevant[1][0].score >= top.score - 4
        and relevant[1][0].cause != top.cause
    ):
        other = relevant[1][0]
        warnings.append(
            "Similar scores for different causes. Compare expected outcomes."
        )
        check += (
            " Alternative: " + other.test[:180] + " Expected: " + other.expected[:160]
        )
    state = "conflict" if conflict else "uncertain" if warnings else "match"
    prompt = compact(top) if state == "match" else ""
    if prompt and top.matched_reports and env:
        prompt += (
            "\nReviewed context: "
            + ", ".join(f"{k}={v}" for k, v in env.items())
            + f" ({top.matched_reports} reports)."
        )
    return Diagnosis(
        state=state,
        prompt=prompt,
        check=check,
        warnings=warnings,
        items=[top]
        + [x[0] for x in relevant[1:3] if x[0].score >= max(22, top.score * 0.55)],
    )
