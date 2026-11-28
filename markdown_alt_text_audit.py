"""Find Markdown image syntax with missing or empty alternative text."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_REFERENCE = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*\S+")
_IMAGE = re.compile(r"!\[([^\]]*)\](?:\(((?:[^()]|\([^()]*\))*)\)|\[([^\]]*)\])")


def audit(markdown: str) -> list[dict]:
    lines = markdown.splitlines()
    references = set()
    fence_char = None
    fence_length = 0
    for line in lines:
        match = _FENCE.match(line)
        if not match:
            if fence_char is None:
                ref = _REFERENCE.match(line)
                if ref:
                    references.add(ref.group(1).strip().casefold())
            continue
        marker = match.group(1)
        if fence_char is None:
            fence_char, fence_length = marker[0], len(marker)
        elif marker[0] == fence_char and len(marker) >= fence_length:
            fence_char = None

    issues = []
    fence_char = None
    fence_length = 0
    for line_number, line in enumerate(lines, 1):
        fence = _FENCE.match(line)
        if fence:
            marker = fence.group(1)
            if fence_char is None:
                fence_char, fence_length = marker[0], len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_length:
                fence_char = None
            continue
        if fence_char or line.startswith("    ") or line.startswith("\t"):
            continue
        scan_line = re.sub(r"(`+).*?\1", "", line)
        for match in _IMAGE.finditer(scan_line):
            alt, destination, label = match.groups()
            if label is not None and label.strip().casefold() not in references:
                continue
            if not alt.strip():
                issues.append({"line": line_number, "issue": "empty-alt", "alt": ""})
    return issues


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit Markdown image syntax for missing or empty alt text.")
    parser.add_argument("file", help="Markdown file path, or - to read standard input")
    args = parser.parse_args(argv)
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    issues = audit(text)
    print(json.dumps({"ok": not issues, "issue_count": len(issues), "issues": issues}, ensure_ascii=False, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
