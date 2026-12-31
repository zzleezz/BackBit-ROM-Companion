"""Print the CHANGELOG.md section for one version, for use as GitHub release notes.

Usage:  python scripts/release_notes.py 1.0.5 [--repo owner/name] > notes.md
        python scripts/release_notes.py v1.0.5 --check-version

Exits with an error if CHANGELOG.md has no section for the version, so a release can't go out without notes.
With --repo, a "Full Changelog" link to the previous published version is added (a section whose text starts
with "Not published" is skipped).
With --check-version, nothing is printed; it is an error if the version isn't the one in core/__init__.py.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = ROOT / "CHANGELOG.md"
UNPUBLISHED = "Not published"          # a section starting with this was tagged but never released
HEADING = re.compile(r"^## \[(?P<version>[^\]]+)\]", re.MULTILINE)


def sections(text: str) -> list[tuple[str, str]]:
    """(version, body) for every "## [x.y.z]" section, newest first, bodies without the heading line."""
    marks = list(HEADING.finditer(text))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = text[m.end():end].split("\n", 1)[1] if "\n" in text[m.end():end] else ""
        out.append((m.group("version"), body.strip()))
    return out


def notes_for(version: str, text: str, repo: str = "") -> str:
    version = version.lstrip("v")
    found = sections(text)
    for i, (ver, body) in enumerate(found):
        if ver == version:
            if not body:
                raise ValueError(f"CHANGELOG.md section for {version} is empty")
            # compare against the previous version that was actually published
            prev = next((v for v, b in found[i + 1:] if not b.startswith(UNPUBLISHED)), "")
            if repo and prev:
                body += f"\n\n**Full Changelog**: https://github.com/{repo}/compare/v{prev}...v{version}"
            return body + "\n"
    raise ValueError(f"CHANGELOG.md has no section for version {version}")


def app_version() -> str:
    m = re.search(r'__version__\s*=\s*"([^"]+)"', (ROOT / "core" / "__init__.py").read_text(encoding="utf-8"))
    if not m:
        raise ValueError("cannot find __version__ in core/__init__.py")
    return m.group(1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("version", help="version or tag, e.g. 1.0.5 or v1.0.5")
    ap.add_argument("--repo", default="", help="owner/name for the Full Changelog link")
    ap.add_argument("--check-version", action="store_true", help="only check it is the app's current version")
    args = ap.parse_args(argv)
    try:
        if args.check_version:
            if args.version.removeprefix("v") != app_version():
                raise ValueError(f"{args.version} does not match the app version {app_version()}")
            return 0
        sys.stdout.write(notes_for(args.version, CHANGELOG.read_text(encoding="utf-8"), args.repo))
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
