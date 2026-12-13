"""Bounded local retrieval benchmark. Uses only synthetic public queries."""

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import math
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CASES = [
    ("matrix rows Python", "python-matrix"),
    ("numeric sort JavaScript", "javascript-sort"),
    ("Node.js pathname", "node-file-url"),
    ("React conditional rendering", "react-zero"),
    ("PostgreSQL null equality", "postgres-null"),
    ("TypeScript undefined dictionary", "typescript-index"),
    ("git ignore tracked", "git-index"),
    ("FastAPI 422", "fastapi-order"),
    ("Linux bad interpreter", "linux-crlf"),
    ("Docker COPY", "docker-context"),
    ("Android ampersand", "android-xml"),
]


def local(url):
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in ("127.0.0.1", "localhost", "::1")
        or parsed.username
    ):
        raise ValueError("Use an isolated local HTTP instance")
    return url.rstrip("/")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(url, payload=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with opener.open(request, timeout=90 if data else 10) as response:
        return json.loads(response.read(1_000_000))


def search(base, query):
    url = base + "/api/v1/search?" + urllib.parse.urlencode({"q": query, "limit": 5})
    return [entry["id"] for entry in fetch(url)["items"]]


def request_case(base, case):
    query, target = case
    start = time.perf_counter()
    try:
        ids = search(base, query)
        status = 200
    except urllib.error.HTTPError as error:
        status, ids = error.code, []
    except (OSError, ValueError, KeyError, TypeError) as error:
        status, ids = type(error).__name__, []
    return {
        "query": query,
        "target": target,
        "status": status,
        "ids": ids,
        "rank": ids.index(target) + 1 if target in ids else None,
        "ms": round((time.perf_counter() - start) * 1000, 3),
    }


def summary(rows):
    times = sorted(row["ms"] for row in rows if row["status"] == 200)
    return {
        "requests": len(rows),
        "errors": len(rows) - len(times),
        "error_rate": 1 - len(times) / len(rows),
        "median_ms": statistics.median(times) if times else None,
        "p95_ms": times[math.ceil(0.95 * len(times)) - 1] if times else None,
        "hit_at_5": statistics.mean(r["rank"] is not None for r in rows),
        "mrr_at_5": statistics.mean(1 / r["rank"] if r["rank"] else 0 for r in rows),
    }


def seed_hash():
    return hashlib.sha256(
        (Path(__file__).parents[1] / "knowledge/seed.json").read_bytes()
    ).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=local)
    parser.add_argument(
        "--requests", type=int, default=55, choices=range(1, 1001), metavar="1..1000"
    )
    parser.add_argument(
        "--workers", type=int, default=4, choices=range(1, 17), metavar="1..16"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        rows = list(
            pool.map(
                lambda i: request_case(args.base, CASES[i % len(CASES)]),
                range(args.requests),
            )
        )
    report = {
        "utc": datetime.datetime.now(datetime.UTC).isoformat(),
        "workers": args.workers,
        "seconds": time.perf_counter() - start,
        "seed_sha256": seed_hash(),
        "summary": summary(rows),
        "raw": rows,
    }
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
