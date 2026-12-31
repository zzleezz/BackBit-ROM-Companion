"""CHANGELOG.md has an entry for the current version, and the release-notes extractor reads it correctly."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from core import __version__  # noqa: E402
from release_notes import CHANGELOG, notes_for  # noqa: E402

REPO = "zzleezz/BackBit-ROM-Companion"
SAMPLE = """# Changelog

## [2.0.0] - 2026-01-03

- Big change.

## [1.1.0] - 2026-01-02

Not published. Its changes are in 2.0.0.

## [1.0.0] - 2026-01-01

- First release.
"""


class TestReleaseNotes(unittest.TestCase):
    def test_current_version_has_changelog_entry(self):
        notes = notes_for(__version__, CHANGELOG.read_text(encoding="utf-8"), REPO)
        self.assertTrue(notes.strip())
        self.assertNotIn(f"## [{__version__}]", notes)              # the heading itself is left out

    def test_section_and_compare_link(self):
        notes = notes_for("v2.0.0", SAMPLE, REPO)
        self.assertTrue(notes.startswith("- Big change."))
        self.assertNotIn("Not published", notes)                    # stops at the next section
        # the link skips the unpublished 1.1.0
        self.assertIn(f"https://github.com/{REPO}/compare/v1.0.0...v2.0.0", notes)
        self.assertNotIn("Full Changelog", notes_for("1.0.0", SAMPLE, REPO))   # nothing earlier to compare with
        self.assertNotIn("Full Changelog", notes_for("2.0.0", SAMPLE))         # no repo given

    def test_missing_or_empty_section_is_an_error(self):
        with self.assertRaises(ValueError):
            notes_for("9.9.9", SAMPLE)
        with self.assertRaises(ValueError):
            notes_for("1.0.0", "## [1.0.0] - 2026-01-01\n\n")


if __name__ == "__main__":
    unittest.main()
