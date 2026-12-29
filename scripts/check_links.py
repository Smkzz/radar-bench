"""Check local Markdown links without making network requests."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse


LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)(?:\s+[^)]*)?\)")


def _markdown_paths(root: Path) -> list[Path]:
    # Include the research guides and evidence beside the top-level documentation.
    paths = list(root.glob("*.md"))
    for name in (
        ".github",
        "docs",
        "evidence",
        "radar_v2",
        "radar_transfer",
        "radar_calendar",
    ):
        paths.extend((root / name).rglob("*.md"))
    return sorted(p for p in paths if p.is_file())


def _heading_targets(path: Path) -> set[str]:
    """GitHub-style fragments for the simple ATX headings used in this repository."""
    result = set()
    in_code = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("```", "~~~")):
            in_code = not in_code
        if in_code:
            continue
        match = re.match(r"^#{1,6}\s+(.+)$", line)
        if not match:
            continue
        plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", match[1])
        slug = re.sub(r"[^\w -]", "", plain.lower().strip()).replace(" ", "-")
        name = slug
        i = 0
        while name in result:
            i += 1
            name = f"{slug}-{i}"
        result.add(name)
    return result


def check(root: Path) -> dict[str, object]:
    findings: list[dict[str, object]] = []
    checked = 0
    for source in _markdown_paths(root):
        text = source.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            parsed = urlparse(target)
            if parsed.scheme in {"http", "https", "mailto"}:
                if parsed.scheme in {"http", "https"} and not parsed.netloc:
                    findings.append(
                        {
                            "path": source.relative_to(root).as_posix(),
                            "target": target,
                            "reason": "URL has no host",
                        }
                    )
                continue
            checked += 1
            relative = unquote(parsed.path)
            candidate = (
                (source.parent / relative).resolve() if relative else source.resolve()
            )
            try:
                candidate.relative_to(root.resolve())
            except ValueError:
                findings.append(
                    {
                        "path": source.relative_to(root).as_posix(),
                        "target": target,
                        "reason": "link escapes repository",
                    }
                )
                continue
            if not candidate.exists():
                findings.append(
                    {
                        "path": source.relative_to(root).as_posix(),
                        "target": target,
                        "reason": "target does not exist",
                    }
                )
            elif (
                parsed.fragment
                and candidate.suffix == ".md"
                and unquote(parsed.fragment) not in _heading_targets(candidate)
            ):
                findings.append(
                    {
                        "path": source.relative_to(root).as_posix(),
                        "target": target,
                        "reason": "heading does not exist",
                    }
                )
    return {
        "status": "PASS" if not findings else "FAIL",
        "local_links_checked": checked,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    arguments = argv if argv is not None else sys.argv[1:]
    root = (
        Path(arguments[0]).resolve()
        if arguments
        else Path(__file__).resolve().parents[1]
    )
    result = check(root)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
