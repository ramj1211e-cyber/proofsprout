"""Export personal Codex hook definitions for review. Does not install or trust hooks."""

import json
import re
import sys
from pathlib import Path


def export():
    root = Path(__file__).resolve().parents[1] / "plugins/proofsprout/hooks"
    # Command strings pass through the user's shell. Reject ambiguous paths.
    if not re.fullmatch(r"[a-zA-Z0-9_./:\\ -]+", str(root)):
        raise ValueError(
            "Use a trusted checkout in a simple path with letters, digits, spaces, dashes or underscores."
        )
    data = json.loads((root / "hooks.json").read_text(encoding="utf-8"))
    for name, groups in data["hooks"].items():
        script = root / ("observe.py" if name == "PostToolUse" else "planner.py")
        for group in groups:
            for hook in group["hooks"]:
                hook["command"] = f'python -I "{script}" --local'
    return data


if __name__ == "__main__":
    json.dump(export(), sys.stdout, indent=2)
