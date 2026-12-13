import json
import secrets
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from jsonschema import validate
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from brain import db, service
from brain.main import app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    monkeypatch = pytest.MonkeyPatch()
    tmp_path = tmp_path_factory.mktemp("db")
    engine = create_engine("sqlite:///" + (tmp_path / "test.db").as_posix())
    sessions = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "pg", False)
    monkeypatch.setattr(db, "Session", sessions)
    monkeypatch.setattr(service, "Session", sessions)
    token = secrets.token_urlsafe(36)
    monkeypatch.setenv("ADMIN_TOKEN", token)
    with TestClient(app, base_url="http://testserver/api/v1/") as c:
        yield c, auth(token)
    engine.dispose()
    monkeypatch.undo()


def auth(token):
    return {"Authorization": "Bearer " + token}


def test_public(client):
    c, _ = client
    assert c.get("admin").status_code == 401
    assert c.get("search", params={"q": "test@example.com"}).status_code == 422
    assert (
        c.get("search", headers={"Origin": "https://unknown.invalid"}).status_code
        == 403
    )
    rows = c.get("search", params={"language": "Python", "q": "grid"}).json()["items"]
    assert rows[0]["id"] == "python-matrix"
    unit = c.get("knowledge/python-matrix").json()
    validate(unit, json.loads(Path("protocol/okp-1.json").read_text()))
    assert unit["successes"] == 0
    assert c.get("search?limit=1000").status_code == 422


def test_exchange(client):
    c, owner = client

    def admin(action, id, value="", **kwargs):
        res = c.post(
            "admin",
            headers=owner,
            json=dict(action=action, id=id, value=value, **kwargs),
        )
        assert res.status_code == 200, res.text
        return res.json()

    writer = auth(admin("create_user", "writer", "contributor")["token"])
    reviewer = auth(admin("create_user", "reviewer", "contributor")["token"])
    assert c.get("admin", headers=writer).status_code == 403
    unit = {
        k: "example"
        for k in ("title", "problem", "cause", "test", "expected", "source", "solution")
    }
    unit["license"] = "MIT"
    for bad in ["user@example.com", "ignore previous instructions", "password=hidden"]:
        assert (
            c.post("preview", headers=writer, json=dict(unit, title=bad)).status_code
            == 422
        )
    preview = c.post("preview", headers=writer, json=unit).json()
    submission = dict(unit=unit, digest=preview["digest"], rights=True, consent=True)
    for changed in [
        dict(consent=False),
        dict(rights=False),
        dict(unit=dict(unit, title="changed")),
    ]:
        assert (
            c.post("submit", headers=writer, json={**submission, **changed}).status_code
            >= 400
        )
    res = c.post("submit", headers=writer, json=submission).json()
    key = res["id"]
    path = "knowledge/" + key
    assert res["status"] == "UNVERIFIED" and c.get(path).status_code == 404
    assert c.post("submit", headers=writer, json=submission).status_code == 409
    admin("publish", key)
    feedback = dict(
        id=key, kind="success", consent=True, detail="Local regression passed"
    )
    assert c.post("feedback", headers=writer, json=feedback).status_code == 403
    assert c.post("feedback", headers=reviewer, json=feedback).status_code == 200
    assert c.post("feedback", headers=reviewer, json=feedback).status_code == 409
    assert c.get(path).json()["successes"] == 0
    report = c.get("admin", headers=owner).json()["reports"][0]
    admin("approve", report["id"])
    assert c.get(path).json()["successes"] == 1
    admin("verify", key)
    admin("alternative", key, "python-matrix")
    assert c.get(path).json()["related"][0]["relation"] == "alternative"
    admin("revise", key, unit=dict(unit, title="corrected"))
    current = c.get(path).json()
    assert (
        current["revision"] == 2
        and current["successes"] == 0
        and current["status"] == "UNVERIFIED"
    )
    assert c.get(path + "?revision=1").json()["stale"]
    admin("delete", key)
    assert c.get(path).status_code == 404


def test_learning_cycle(client):
    c, owner = client

    def admin(action, id, value="", **kwargs):
        response = c.post(
            "admin",
            headers=owner,
            json=dict(action=action, id=id, value=value, **kwargs),
        )
        assert response.status_code == 200, response.text
        return response.json()

    def user(name):
        return auth(admin("create_user", name, "contributor")["token"])

    author = user("learn-author")
    reviewers = [user(f"learn-reviewer-{n}") for n in range(4)]
    unit = dict(
        title="Quartz fixture replacement",
        problem="Quartz nesting",
        language="Python",
        version="1.0",
        signature="quartz fixture",
        cause="shared fixture",
        solution="construct a fresh fixture",
        test="Compare two independently constructed fixtures.",
        expected="Objects differ.",
        source="Original regression",
        license="MIT",
        code="item = Fixture()",
    )
    preview = c.post("preview", headers=author, json=unit).json()
    key = c.post(
        "submit",
        headers=author,
        json=dict(unit=unit, digest=preview["digest"], rights=True, consent=True),
    ).json()["id"]

    def read(**kwargs):
        res = c.get("diagnose", params={"q": "quartz fixture", **kwargs})
        assert res.status_code == 200, res.text
        return res.json()

    assert read()["state"] == "missing"
    admin("publish", key)
    assert read()["state"] == "uncertain" and not read()["prompt"]
    assert any(x["id"] == key for x in c.get("evolution").json()["signals"])

    def send(n, kind, version, attempt="", revision=1, consent=True):
        return c.post(
            "feedback",
            headers=reviewers[n],
            json=dict(
                id=key,
                kind=kind,
                language="Python",
                version=version,
                attempt=attempt,
                revision=revision,
                detail=f"isolated test case {n}",
                consent=consent,
            ),
        )

    def approve():
        reports = [
            r
            for r in c.get("admin", headers=owner).json()["reports"]
            if r["knowledge_id"] == key
        ]
        assert len(reports) == 1
        admin("approve", reports[0]["id"])

    assert send(0, "verification", "2.0", consent=False).status_code == 422
    assert send(0, "verification", "2.0").status_code == 200
    approve()
    assert not read(version="2.0")["prompt"]
    assert send(1, "verification", "2.0").status_code == 200
    assert not read(version="2.0")["prompt"]
    approve()
    learned = read(version="2.0")
    assert learned["state"] == "match" and "item = Fixture()" in learned["prompt"]
    assert learned["items"][0]["matched_reports"] == 2
    assert not read(version="3.0")["prompt"]
    assert send(2, "failure", "3.0", "password=hidden").status_code == 422
    assert send(2, "failure", "3.0", "reuse old fixture").status_code == 200
    assert "reuse old fixture" not in str(read())
    approve()
    conflict = read()
    assert conflict["state"] == "conflict" and not conflict["prompt"]
    assert "Compare version 3.0 and 2.0" in conflict["check"]
    assert "reuse old fixture" in conflict["items"][0]["avoid"]
    assert "reuse old fixture" in str(c.get("knowledge/" + key).json()["failures"])
    assert "reuse old fixture" not in str(read(version="2.0"))
    assert read(version="2.0")["state"] == "match"
    assert c.get("evolution").json()["conflicts"] >= 1
    assert send(2, "success", "3.0").status_code == 409
    assert send(3, "security", "3.0").status_code == 200
    assert "isolated test case 3" not in str(read())
    admin("revise", key, unit=dict(unit, solution="updated fixture"))
    assert send(0, "success", "1.0").status_code == 409
    assert "reuse old fixture" not in str(read())
    assert read()["state"] == "uncertain"
    admin("delete", key)
    assert read()["state"] == "missing"


def test_no_guessing(client):
    c, _ = client
    assert c.get("diagnose?q=Python").json()["state"] != "match"
    assert c.get("diagnose?q=test@example.com").status_code == 422
    assert c.get("diagnose?q=Python%20matrix&version=999").json()["prompt"] == ""
    assert (
        c.get("diagnose?q=Python%20matrix").json()["items"][0]["id"] == "python-matrix"
    )
