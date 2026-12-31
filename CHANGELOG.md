# Changelog

Each release's notes on GitHub are taken from its section below. Add a section for the new version (headed
`## [x.y.z] - YYYY-MM-DD`) before tagging; the release build fails if the section is missing.

## [1.0.6] - 2026-12-31

### Security
- Text from ROM packs and sha.txt files is always shown as plain text. A crafted entry could previously make the
  app load an image from a network share, which on Windows can expose the user's login hash.
- Release builds use pinned package and action versions, and only the publishing step can write to the repository.

### Fixes
- The app no longer fails to start after adding certain manufacturer names (e.g. "Acorn2" next to "Acorn"), or when a
  user data file is damaged. Damaged files are kept as a backup and reported, and undamaged ROM entries are still loaded.
- Editing a ROM keeps its curated chip descriptions, BackBit options, hardware warnings and part numbers.
- Compare: a blank dump is no longer reported as a content match with a reference that has a blank area.
- Malformed ROM packs show an error instead of closing the app.
- Machines with similar names ("Foo" / "Foo+") or non-Latin names are no longer merged into one.
- A change that could not be saved is undone instead of being written by the next save.
- Importing a ROM pack no longer changes the name or manufacturer of a machine you already have.
- Files too large to be ROM images are refused in the Add / Edit dialog and the sha.txt tab.
- The sha.txt tab's status messages stay visible, and deleting a ROM in a packaged build no longer shows a
  "Partly saved" warning.

## [1.0.5] - 2026-11-02

v1.0.4 was tagged but never published (a test crashed on the macOS builds), so this release includes all of
its changes.

### ROM database
- **ZX Spectrum 128K (Toastrack):** the ROM is a single 32KB chip in IC5. Removed the incorrect "IC5 + IC2
  split ROM" note (IC2 is the Z80 CPU).
- **ZX Spectrum 128K / +2 / +2A / +2B / +3:** the original mask ROMs are 27256 pin-compatible, so they read
  directly with the BackBit 27256 setting. Removed the generic "lift any active-HIGH select" warning from these
  chips.
- **Grey +2:** the ROM socket is IC8 (was IC7).
- **+2 / +2A / +2B / +3:** new warning that the ROMs are fitted "upside down" (pin 1 towards the bottom of the
  board).
- **+2A / +2B / +3:** each ROM version is now shown as its two separate chips, IC7 (ROM 0 + 1) and IC8
  (ROM 2 + 3). Each entry names its partner chip and warns against mixing chips from different versions.
- **+2B / +3B:** added the Spanish v4.1 ROM pair (40094s in IC7, 40101s in IC8).
- **ZX Spectrum 48K:** corrected the EPROM replacement information (board changes are needed: pin 1 to +5V,
  a chip-select OR gate, and pin 27 handling) and removed an incorrect daughterboard note.
- The database now has 49 machines and 227 ROM entries.

### Lookup tab
- Machines are sorted by manufacturer, then by name in natural order (Commodore 64 before Commodore 128).
- Machines start collapsed. New **Expand all** and **Collapse all** buttons. Search results open their
  machines, and clearing the search restores what was open before.
- Warning and note text can be selected and copied, and web links in it are clickable.

### Fixes
- Fixed a test crash that stopped the macOS builds of v1.0.4.

## [1.0.4] - 2026-11-02

Not published. Its changes are in 1.0.5.

## [1.0.3] - 2026-11-02

### BackBit menu settings
- Database entries now use the BackBit ROM menu names (confirmed on a real tester). Chips with no menu entry of
  their own are mapped to the one to use, with warnings for mask ROM chip selects:
  23256 → 27256, 23512 → 27512, 231024 → 531000, MCM68364 / 68764 / 68766 → 2364, 27C010 → 27100-0 (plus a
  27100-1 alternative), 27C020 → 27200, 27C040 → 27040, 27C080 → 27080, 27C800 → 27800.
- 42-pin chips are supported.
- New machine: Amiga CD32 system ROM 391640-03 (1MB, 42-pin, 27800).

### Compare tab: suspect pins
- Diagnosed faults are mapped to chip pins and ZIF socket pins, using datasheet pin tables for every BackBit
  setting in the database (except the MOS 6540).
- Chip-type picker (set automatically from the database match), a "Pins to check" summary, and a Suspect pins
  tab with the ZIF socket highlighting the pins (hover for details).
- 16-bit (27C400 / Kickstart) dumps are diagnosed as D0–D15 with word address lines, with a byte-order choice.
  Faulty byte-swapped dumps are aligned to the reference first.

## [1.0.2] - 2026-11-01

### Commodore Amiga
- 9 Amiga machines and 52 ROM entries from MAME: A1000 bootstrap, A500 / A2000 (Kickstart 1.2–3.2.2),
  A500 Plus, A600, A3000, A1200, A4000, A4000T (HI/LO pairs), CDTV Kickstart 1.3 and Logica Diagnostic 2.0.
- 40-pin chips use the BackBit 40-Pin → 27400 setting, with warnings for 256KB chips (doubled read), HI/LO
  pairs and 16-bit byte order.
- Dumps whose 16-bit words are byte-swapped are identified, and Compare treats them as a content match, not a
  fault.

## [1.0.1] - 2026-11-01

- 23128 mask ROMs are read with the 27128 setting (the BackBit has no 23128 entry), with a Hardware / Polarity
  Warning that Pin 27 must be held high with an interposer.
- The Lookup tab shows the warning under the menu badge; the Inspector shows it for identified ROMs.

## [1.0.0] - 2026-11-01

- First release.
