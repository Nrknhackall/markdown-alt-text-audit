"""Find Markdown image syntax with missing or empty alternative text."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_REFERENCE = re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*\S+")
_IMAGE = re.compile(r"!\[([^\]]*)\](?:\(((?:[^()]|\([^()]*\))*)\)|\[([^\]]*)\])")
_INLINE_CODE = re.compile(r"(?<!`)(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`)", re.DOTALL)


def _mask_inline_code(text: str) -> str:
    return _INLINE_CODE.sub(lambda match: "".join("\n" if char == "\n" else " " for char in match.group()), text)


def _is_escaped(text: str, position: int) -> bool:
    backslashes = 0
    position -= 1
    while position >= 0 and text[position] == "\\":
        backslashes += 1
        position -= 1
    return backslashes % 2 == 1


def _is_fence_open(match: re.Match[str]) -> bool:
    marker, info = match.groups()
    return marker[0] != "`" or "`" not in info


def _is_fence_close(match: re.Match[str], fence_char: str, fence_length: int) -> bool:
    marker, trailing = match.groups()
    return (
        marker[0] == fence_char
        and len(marker) >= fence_length
        and not trailing.strip(" \t")
    )


def audit(markdown: str) -> list[dict]:
    lines = markdown.splitlines()
    references = set()
    fence_char = None
    fence_length = 0
    for line in lines:
        match = _FENCE.match(line)
        if fence_char is not None:
            if match and _is_fence_close(match, fence_char, fence_length):
                fence_char = None
            continue
        if not match:
            ref = _REFERENCE.match(line)
            if ref:
                references.add(ref.group(1).strip().casefold())
            continue
        if not _is_fence_open(match):
            continue
        marker = match.group(1)
        fence_char, fence_length = marker[0], len(marker)

    issues = []
    fence_char = None
    fence_length = 0
    chunk: list[tuple[int, str]] = []

    def scan_chunk() -> None:
        if not chunk:
            return
        masked_lines = _mask_inline_code("\n".join(line for _, line in chunk)).split("\n")
        for (line_number, _), line in zip(chunk, masked_lines):
            for match in _IMAGE.finditer(line):
                if _is_escaped(line, match.start()):
                    continue
                alt, destination, label = match.groups()
                if label is not None and label.strip().casefold() not in references:
                    continue
                if not alt.strip():
                    issues.append({"line": line_number, "issue": "empty-alt", "alt": ""})
        chunk.clear()

    for line_number, line in enumerate(lines, 1):
        fence = _FENCE.match(line)
        if fence_char is not None:
            if fence and _is_fence_close(fence, fence_char, fence_length):
                fence_char = None
            continue
        if fence and _is_fence_open(fence):
            scan_chunk()
            marker = fence.group(1)
            fence_char, fence_length = marker[0], len(marker)
            continue
        if not line or line.startswith("    ") or line.startswith("\t"):
            scan_chunk()
            continue
        chunk.append((line_number, line))
    scan_chunk()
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
