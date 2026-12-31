"""Regression tests for the bugs found in the code audit after v1.0.5."""

import json
import os
import random
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("win"):
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from PyQt6.QtCore import Qt, QUrl  # noqa: E402
from PyQt6.QtGui import QImage  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

import core.database as dbmod  # noqa: E402
import main as appmain  # noqa: E402
import release_notes  # noqa: E402
from core import __version__  # noqa: E402
from core.analyzer import MAX_FILE_SIZE, compare_images  # noqa: E402
from core.database import DEFAULT_DB_PATH, DatabaseError, RomDatabase, rom_to_dict  # noqa: E402
from core.shatxt import entry_from_file  # noqa: E402
from qt_helpers import dispose  # noqa: E402
from ui.lookup_tab import LookupTab  # noqa: E402
from ui.rom_dialog import RomEditDialog, confirm_delete  # noqa: E402
from ui.shatxt_tab import ShaTxtTab  # noqa: E402
from ui.widgets import plain_tip  # noqa: E402

APP = QApplication.instance() or QApplication(sys.argv)


def rom(name="R", **extra):
    return {"name": name, "size": 8192, "pins": 24, "backbit": [{"setting": "2364", "pins": 24, "chip": "c"}], **extra}


def pack(*roms, name="M", **machine):
    return {"machines": [{"name": name, "roms": list(roms), **machine}]}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.user, self.imp = self.tmp / "user.json", self.tmp / "imp.json"
        shutil.copy(DEFAULT_DB_PATH, self.tmp / "db.json")
        self.db = self.open()

    def open(self):
        return RomDatabase(self.tmp / "db.json", self.imp, self.user)

    def widget(self, w):
        self.addCleanup(dispose, w)
        return w


class TestUserFiles(Base):
    def test_damaged_files_are_kept_and_reported(self):
        for path in (self.user, self.imp):
            for content in (b"[]", b"\xff\xfe{", b'{"ro', b"null"):
                with self.subTest(path=path.name, content=content):
                    path.write_bytes(content)
                    db = self.open()
                    self.assertEqual((db.builtin_rom_count, len(db.load_warnings)), (227, 1))
                    backups = sorted(self.tmp.glob(f"{path.stem}.corrupt*.json"), key=lambda p: p.stat().st_mtime_ns)
                    self.assertIn(content, [b.read_bytes() for b in backups])
                    self.assertEqual(self.open().load_warnings, [])       # reported once
            self.assertEqual(len(list(self.tmp.glob(f"{path.stem}.corrupt*.json"))), 4)   # none overwritten

    def test_one_bad_entry_does_not_lose_the_others(self):
        good = self.db.upsert_rom("Foo", "", rom()).rom_id
        data = json.loads(self.user.read_text(encoding="utf-8"))
        data["roms"]["bad"] = {"id": "bad"}
        self.user.write_text(json.dumps(data), encoding="utf-8")
        db = self.open()
        self.assertIsNotNone(db.rom_by_id(good))
        self.assertIn("bad", db.load_warnings[0])
        self.assertEqual(self.open().load_warnings, [])
        self.assertIn('"bad"', (self.tmp / "user.corrupt.json").read_text(encoding="utf-8"))

    def test_unreadable_file_is_not_replaced(self):
        self.user.mkdir()                       # exists, but reading it raises OSError
        with self.assertRaises(DatabaseError):
            self.open()
        self.assertTrue(self.user.is_dir())

    def test_failed_save_is_undone(self):
        rid = self.db.upsert_rom("Foo", "", rom()).rom_id
        sha_txt = self.tmp / "sha.txt"
        sha_txt.write_text("a" * 40 + "  X\n")
        with mock.patch.object(dbmod, "_atomic_write_json", side_effect=OSError("disk full")):
            for change in (lambda: self.db.upsert_rom("Lost", "", rom()), lambda: self.db.delete_rom(rid),
                           lambda: self.db.apply_import(self.db.plan_import(pack(rom("Lost")))),
                           lambda: self.db.import_sha_txt(sha_txt)):
                self.assertRaises(OSError, change)
        self.db.upsert_rom("Bar", "", rom())
        db = self.open()
        self.assertEqual({r.machine_name for r in db.all_roms() if r.is_user_entry}, {"Foo", "Bar"})
        self.assertEqual((self.db.imported_count, db.imported_count), (0, 0))


class TestMachinesAndPacks(Base):
    def test_similar_names_stay_separate(self):
        names = ["Foo", "Foo+", "Ёж", "日本"]
        for n in names:
            self.db.upsert_rom(n, "", rom("R " + n))
        found = {m.name: [r.name for r in m.roms] for m in self.open().machines if m.id.startswith("user_")}
        self.assertEqual(found, {n: ["R " + n] for n in names})

    def test_malformed_packs_are_rejected_cleanly(self):
        for bad in ({**pack(rom()), "format_version": [1]},):
            self.assertRaises(ValueError, self.db.plan_import, bad)
        deep = self.tmp / "deep.json"
        deep.write_text('{"machines":' + "[" * 200000 + "]" * 200000 + "}")
        self.assertRaises(ValueError, self.db.plan_import, deep)
        bank = {"name": "b", "sha1": "a" * 40, "offset": 0, "size": 1}
        for bad in (pack(rom(backbit=5)), pack(rom(size=float("inf"))), pack(rom(banks=7)), pack(5),
                    pack(rom(banks=[{**bank, "offset": -1}])), pack(rom(banks=[{**bank, "size": 0}])),
                    {"machines": [{"name": "M", "roms": 5}]}):
            plan = self.db.plan_import(bad)
            self.assertEqual((len(plan.invalid), len(plan.to_add)), (1, 0), bad)
        self.assertEqual(self.db.plan_import(pack(rom(socket=None))).to_add[0].rom["socket"], "")

    def test_pack_does_not_change_existing_machine(self):
        m = self.db.machines[0]
        before = (m.name, m.manufacturer)
        self.db.apply_import(self.db.plan_import(pack(rom(), name=m.name.upper(), manufacturer="Someone Else")))
        after = self.db.machine_by_id(m.id)
        self.assertEqual((after.name, after.manufacturer), before)
        self.assertIn("R", [r.name for r in after.roms])

    def test_long_whitespace_line_is_fast(self):
        t = time.perf_counter()
        entries, _ = RomDatabase.parse_sha_txt("a" * 40 + " *x" + " " * 200_000 + "y")
        self.assertLess(time.perf_counter() - t, 2)
        self.assertTrue(entries[0][1].startswith("x"))


class TestBlankCompare(unittest.TestCase):
    def test_blank_dump_is_not_a_match(self):
        data = random.Random(1).randbytes(8192)
        for fill in (b"\xff", b"\x00"):
            blank = fill * 8192
            r = compare_images(blank, data + blank)
            self.assertEqual(r.verdict, "different")
            self.assertGreater(r.diff_count, 0)
            self.assertIn("File A is blank", [d.title for d in r.diagnoses])
            r = compare_images(data + blank, blank)
            self.assertEqual(r.verdict, "different")
            self.assertIn("File B is blank", [d.title for d in r.diagnoses])
            self.assertEqual(compare_images(data, data + blank).verdict, "content_match")


class TestUi(Base):
    def test_pack_text_is_never_rendered_as_html(self):
        img = QImage(300, 200, QImage.Format.Format_RGB32)
        img.fill(0)
        img.save(str(self.tmp / "p.png"))
        tag = f"<img src=\"{QUrl.fromLocalFile(str(self.tmp / 'p.png')).toString()}\">"
        text = {k: tag for k in ("name", "description", "socket", "chip_type", "source")}
        self.db.apply_import(self.db.plan_import(pack(rom(**text, part_numbers=[tag], id="x'>" + tag), name=tag,
                                                      manufacturer=tag)))
        win = self.widget(appmain.MainWindow(self.db))
        entry = next(r for r in self.db.all_roms() if r.is_user_entry)
        win.show_rom_in_lookup(entry.id)
        tab = win.lookup
        for label in (tab.title, tab.desc, tab.f_parts, tab.f_socket, tab.f_pins, tab.f_source, tab.badge,
                      win.compare.chip_info):
            self.assertEqual(label.textFormat(), Qt.TextFormat.PlainText)
        self.assertIn(tag, tab.f_socket.text())
        item = tab.tree.currentItem()
        for tip in (item.toolTip(0), item.parent().toolTip(0), plain_tip(tag + "\nx")):
            self.assertNotIn("<img", tip)
        self.assertEqual(plain_tip("a < b\nc"), "a < b\nc")
        html = win.inspector._match_html(dbmod.Match("a" * 40, "d", "builtin", entry))
        self.assertNotIn("<img", html)

    def test_manufacturer_names_with_numbers_sort(self):
        for maker in ("Acorn2", "Acorn", "9²", "²", "9" * 5000):
            self.db.upsert_rom("Machine " + maker[:9], maker, rom())
        self.widget(LookupTab(self.open()))

    def test_saving_an_unchanged_entry_changes_nothing(self):
        saved = {}
        yes = QMessageBox.StandardButton.Yes
        with mock.patch.object(self.db, "upsert_rom", side_effect=lambda m, mf, d, **k: saved.update(d) or
                               dbmod.SaveResult(k["rom_id"], True)), \
                mock.patch("ui.rom_dialog.QMessageBox.question", return_value=yes):
            for r in self.db.all_roms():
                dlg = RomEditDialog(self.db, rom=r)
                saved.clear()
                dlg._save()
                before = rom_to_dict(r)
                for d in (before, saved):
                    d.pop("source"), d.pop("id", None)
                self.assertEqual(saved, before, r.id)
                dispose(dlg)

    def test_editing_settings_still_works(self):
        r = self.db.rom_by_id("zx48_rom")
        dlg = self.widget(RomEditDialog(self.db, rom=r))
        dlg.eprom_setting.setText("27C256")
        dlg.chip_type.setText("New type")
        dlg._save()
        opts = self.db.rom_by_id("zx48_rom").backbit
        self.assertEqual((opts[0].chip, opts[0].warning), ("Original New type", r.backbit[0].warning))
        self.assertEqual(opts[1].setting, "27256")

    def test_oversized_files_are_refused(self):
        big = self.tmp / "big.bin"
        with big.open("wb") as fh:
            fh.truncate(MAX_FILE_SIZE + 1)
        self.assertRaises(ValueError, entry_from_file, big)
        dlg = self.widget(RomEditDialog(self.db))
        with mock.patch("ui.rom_dialog.QFileDialog.getOpenFileName", return_value=(str(big), "")), \
                mock.patch("ui.rom_dialog.QMessageBox.critical") as err:
            dlg._fill_from_file()
        self.assertTrue(err.called)
        self.assertEqual((dlg.size.value(), dlg.sha1.text()), (8192, ""))
        with mock.patch.object(dbmod, "MAX_TEXT_SIZE", 10):
            self.assertRaises(ValueError, self.db.import_sha_txt, big)

    def test_shatxt_status_stays_visible(self):
        tab = self.widget(ShaTxtTab(self.db))
        tab.builtin_btn.setChecked(True)
        QTest.qWait(300)                       # past the delayed preview update
        self.assertIn("Added", tab.count_label.text())

    def test_delete_in_packaged_build_has_no_warning(self):
        self.db.master_writable = False
        with mock.patch("ui.rom_dialog.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes), \
                mock.patch("ui.rom_dialog.QMessageBox.warning") as warn:
            self.assertTrue(confirm_delete(None, self.db, self.db.rom_by_id("c64_char")))
        self.assertFalse(warn.called)
        self.assertIsNone(self.open().rom_by_id("c64_char"))


class TestReleaseTag(unittest.TestCase):
    def test_tag_must_match_app_version(self):
        self.assertEqual(release_notes.main([f"v{__version__}", "--check-version"]), 0)
        with mock.patch("sys.stderr"):
            self.assertEqual(release_notes.main(["v0.0.1", "--check-version"]), 1)


if __name__ == "__main__":
    unittest.main()
