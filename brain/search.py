"""Small offline concept index. No model downloads or external inference."""

import hashlib
import math
import re
from collections import Counter

GROUPS = [
    "matrix grid nested",
    "change edit mutate modify",
    "shared alias reference references",
    "js javascript",
    "ts typescript",
    "py python",
    "postgres postgresql psql",
    "array list arrays",
    "copy clone duplicate",
    "order sort sorting sorted",
    "failure failed error exception",
    "container docker image",
    "branch checkout git",
    "async promise await asynchronous",
    "dependency dependencies package",
    "missing absent undefined",
    "null none nullable",
    "file path directory",
    "timeout slow latency",
    "unique distinct deduplicate",
    "linux unix bash shell",
    "react jsx component",
    "node nodejs",
    "string text str",
    "fastapi pydantic",
    "android kotlin",
    "port bind listen",
    "validation validate invalid",
    "integer number numeric",
    "cache cached caching",
    "uppercase lowercase case",
    "delete remove unlink",
    "join combine concatenate",
]
concept = {w: g.split()[0] for g in GROUPS for w in g.split()}


def terms(value):
    return [
        w
        for w in re.findall(r"[\w]+", value.casefold())
        if w
        not in {
            "a",
            "the",
            "is",
            "how",
            "to",
            "of",
            "my",
            "why",
            "with",
            "on",
            "in",
            "do",
            "an",
            "for",
            "and",
            "i",
        }
    ]


def embed(value):
    v = [0.0] * 384
    for word, count in Counter(concept.get(t, t) for t in terms(value)).items():
        h = int.from_bytes(
            hashlib.blake2b(word.encode(), digest_size=4).digest(), "little"
        )
        v[h % 384] += (1 + math.log(count)) * (1 if h & 512 else -1)
    norm = math.sqrt(sum(i * i for i in v)) or 1
    return [i / norm for i in v]


def document(data):
    return " ".join(
        data[k]
        for k in (
            "title",
            "language",
            "framework",
            "signature",
            "problem",
            "cause",
            "solution",
            "category",
            "os",
            "version",
        )
    )


def rank(q, e, vec):
    words = set(terms(q))
    overlap = len(words.intersection(terms(e.body))) / max(1, len(words))
    sim = sum(float(a) * b for a, b in zip(e.vector, vec))
    signature = e.data["signature"].lower()
    exact = bool(q and signature and (q.lower() in signature or signature in q.lower()))
    return round(
        overlap * 55
        + max(0, sim) * 35
        + int(exact) * 30
        + int(bool(q and q.lower() in e.data["title"].lower())) * 15,
        3,
    )
