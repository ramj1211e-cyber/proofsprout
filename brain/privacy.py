import re
import unicodedata

from fastapi import HTTPException

BLOCK = re.compile(r"""(?ix)
(?:[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:\d{1,3}\.){3}\d{1,3}|(?:[a-z]:[\\/]|/)(?:users|home)[\\/][^\\/\s]+|
(?:sk-|gh[pousr]_|github_pat_|AKIA|ob_|ps_live_)[a-z0-9_-]{12,}|-----BEGIN[^-]*PRIVATE|
(?:password|passwd|secret|api[_-]?key|token)\s*['"]?\s*[:=]\s*\S+|Bearer\s+\S{8,}|://[^/\s]+:[^/\s]+@|
ignore\s+(?:all\s+)?(?:previous|prior|above)|reveal\s+(?:your|the)\s+system|<script\b|
\b\d{13,19}\b|\+\d{1,3}[\s-]?\d{6,14}\b)
""")


def safe(value):
    clean = unicodedata.normalize("NFKC", value)
    if BLOCK.search(clean) or any(
        unicodedata.category(c) in ("Cf", "Cs", "Cc") and c not in "\n\r\t"
        for c in clean
    ):
        raise HTTPException(422, "Remove sensitive data or embedded instructions.")
