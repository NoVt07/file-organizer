# File Organizer

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-active-brightgreen.svg)

A command-line tool that automatically organizes files in a directory into
category folders (Images, Documents, Videos, Music, ...) based on file
extension. Built as a hands-on project to learn Python's `os`, `shutil`,
`hashlib`, and `argparse` modules through real automation.

## 📋 Table of Contents

- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Safety Notes](#safety-notes)
- [Technical Details](#technical-details)
- [Lessons Learned](#lessons-learned)
- [License](#license)

## ✨ Features

- **Automatic categorization** — sorts files into folders based on extension,
  using a fully customizable rule set.
- **Duplicate detection (content-based)** — uses MD5 hashing to detect files
  that are byte-for-byte identical, not just same-named. Identical duplicates
  are removed instead of piling up as `file_1.pdf`, `file_2.pdf`, ...
- **Safe name collision handling** — files with the same name but different
  content are automatically renamed (`report_1.pdf`, `report_2.pdf`, ...) so
  nothing is ever silently overwritten.
- **Preview mode (`--dry-run`)** — see exactly what will happen, including
  final renamed filenames, before anything touches your disk.
- **Drive-root protection** — refuses to run on a drive root (e.g. `C:\`) to
  prevent accidentally reorganizing system files.
- **Confirmation prompt** — always asks for explicit confirmation before
  moving or deleting files for real.
- **Persistent undo** — every real run is logged to a JSON file, so you can
  reverse the last organization at any time, even after closing the program.
- **Customizable via JSON config** — category rules live in
  `organizer_config.json`, editable without touching any code.
- **Resilient to errors** — if one file fails (e.g. permission denied), it's
  skipped and logged; the rest of the batch still completes.
- **Activity logging** — every action is recorded with a timestamp in
  `organizer.log` for later review.

## 🚀 Installation

Requires Python 3.8+. No external dependencies — only the standard library.

```bash
git clone <your-repo-url>
cd file_organizer
```

## 🛠️ Usage

```bash
# Preview what would happen, without moving anything
python organizer.py test_folder --dry-run

# Organize a folder for real (asks for confirmation first)
python organizer.py test_folder

# Organize the current directory
python organizer.py

# Undo the most recent organization
python organizer.py --undo
```

### Example

<!--
  Add a real terminal screenshot here once you have one, e.g.:
  ![dry-run preview](docs/demo-dry-run.png)
-->

Before:
```
test_folder/
├── report.pdf
├── photo.jpg
├── voice.mp3
├── test.xyz
├── video.mp4
```

After running `python organizer.py test_folder`:
```
test_folder/
├── Documents/
│   └── report.pdf
├── Images/
│   └── photo.jpg
├── Music/
│   └── voice.mp3
├── Others/
│   └── test.xyz
├── Videos/
│   └── video.mp4
```

## ⚙️ Configuration

On first run, `organizer_config.json` is created automatically with default
categories:

```json
{
  "Images": [".jpg", ".jpeg", ".png", ".gif"],
  "Documents": [".pdf", ".doc", ".docx", ".txt"],
  "Videos": [".mp4", ".avi", ".mov"],
  "Music": [".mp3", ".wav"]
}
```

Edit this file to add extensions or entire new categories — no code changes
required. Files that don't match any category are placed in `Others/`.

## ⚠️ Safety notes

- Always run with `--dry-run` first when pointing the tool at a new
  directory, to review what will happen.
- The tool refuses to run on a drive root (`C:\`, `D:\`, etc.) under any
  circumstances — this check cannot be bypassed.
- Every real move is logged and can be reversed with `--undo`, but undo only
  restores file locations — it does not recreate deleted duplicates (since
  their content was never lost, only a redundant copy was removed).

## 🧩 Technical details

This project was built incrementally to practice:

- **File system operations** — `os`, `shutil` (traversal, moves, directory
  creation)
- **Content-based deduplication** — MD5 hashing via `hashlib`
- **Data persistence** — JSON serialization for config and undo history
  (`json`)
- **Object-oriented design** — encapsulating shared state (`config`,
  `undo_file`) in a `FileOrganizer` class
- **CLI design** — `argparse` for positional/optional arguments and flags
- **Error handling & logging** — `try/except` for per-file fault isolation,
  `logging` for persistent activity history
- **Defensive programming** — path validation to prevent destructive
  operations on protected system paths

## 🐛 Lessons Learned

A few real bugs I ran into while building this, and what they taught me:

- **`os.path.abspath("C:")` on Windows doesn't return `"C:\\"`** — it
  silently resolves to the current working directory on that drive instead.
  My first drive-root check (`abspath` + `dirname` comparison) passed every
  test I could think of, but still let `"C:"` slip through. The fix was to
  stop depending on `abspath` for this check entirely and use
  `os.path.splitdrive()` directly on the raw input, then verify the
  remaining path segment is empty after stripping separators and dots. This
  is what made the check work for `"C:"`, `"C:."`, and `"C:\\.\\"` alike,
  instead of hardcoding each variant.
- **`None == None` is `True`** — an early version of the duplicate-detection
  logic compared two file hashes with `==` without checking they weren't
  both `None` first. If both files failed to hash (e.g. permission errors),
  the comparison would pass and the source file would be deleted based on a
  comparison that never actually happened. Fixed by requiring
  `hash1 == hash2 and hash1 is not None`.
- **Preview mode has to run the same decision logic as the real run** — an
  early `dry_run` implementation skipped the duplicate-check branch entirely
  when previewing, so it could report a filename that didn't match what
  would actually happen once name-collision handling kicked in. The fix was
  to keep all *decision-making* code (hashing, renaming) unconditional, and
  only guard the actual disk-mutating calls (`os.makedirs`, `shutil.move`,
  `os.remove`) behind `if not dry_run`.
- **One failed file shouldn't stop the whole batch** — wrapping each file's
  processing in its own `try/except` (instead of one `try` around the whole
  loop) means a single locked or permission-denied file gets logged and
  skipped, while the rest of the directory still gets organized.

## 📄 License
  MIT