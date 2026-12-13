"""Independent, hand-written checks. Never execute code from knowledge records."""

import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_seed_shape():
    units = json.loads(
        (Path(__file__).parents[1] / "knowledge/seed.json").read_text("utf8")
    )
    assert len({unit["id"] for unit in units}) == len(units) >= 11
    for unit in units:
        for field in (
            "problem",
            "cause",
            "solution",
            "test",
            "expected",
            "source",
            "failures",
        ):
            assert unit[field]
        assert unit["license"] == "Apache-2.0"


def test_matrix():
    bad = [[0] * 2] * 3
    bad[0][1] = 4
    assert bad[2][1] == 4
    good = [[0] * 2 for _ in range(3)]
    good[0][1] = 4
    assert good == [[0, 4], [0, 0], [0, 0]]


@pytest.mark.skipif(not shutil.which("git"), reason="Git unavailable")
def test_git_index(tmp_path, monkeypatch):
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "--quiet")
    log = tmp_path / "demo.out"
    log.write_text("demo")
    git("add", "-f", "--", log.name)
    (tmp_path / ".gitignore").write_text("*.out\n")
    assert git("ls-files", "--", log.name) == log.name
    git("rm", "--cached", "--", log.name)
    assert not git("ls-files", "--", log.name)
    assert log.read_text() == "demo"
    assert git("check-ignore", "--", log.name) == log.name


@pytest.mark.parametrize("static_first", [False, True])
def test_fastapi_order(static_first):
    app = FastAPI()

    def detail(item_id: int):
        return item_id

    def summary():
        return "all"

    paths = [("/items/summary", summary), ("/items/{item_id}", detail)]
    for route, handler in paths if static_first else reversed(paths):
        app.get(route)(handler)
    with TestClient(app) as client:
        response = client.get("/items/summary")
        assert response.status_code == (200 if static_first else 422)
        if static_first:
            assert response.json() == "all"
        assert client.get("/items/8").json() == 8


def test_android_xml_syntax_only():
    with pytest.raises(ET.ParseError):
        ET.fromstring('<string name="title">Tea & Coffee</string>')
    assert (
        ET.fromstring('<string name="title">Tea &amp; Coffee</string>').text
        == "Tea & Coffee"
    )
