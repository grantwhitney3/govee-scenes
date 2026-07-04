#!/usr/bin/env python3
"""Run govee-sync with UTF-8 file writes (fixes Windows UnicodeEncodeError).

The upstream govee-python export uses Path.write_text() without encoding,
which fails on Windows (cp1252) when device or scene names contain non-ASCII
characters. This wrapper forces UTF-8 for all write_text calls.

Usage:
    python run_govee_sync.py

Note: govee-sync exports into a local govee/ folder. That folder shadows the
installed govee-python package and breaks apply_scenes.py. After exporting,
either remove govee/ or run apply_scenes.py from a different approach:

    Remove-Item -Recurse -Force govee
    python apply_scenes.py --list-devices
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path


def _force_utf8_write_text() -> None:
    original = Path.write_text

    def write_text(self, data, encoding=None, errors=None, newline=None):
        if encoding is None:
            encoding = "utf-8"
        return original(self, data, encoding=encoding, errors=errors, newline=newline)

    Path.write_text = write_text  # type: ignore[method-assign]


def main() -> None:
    # Prefer the installed package over a partial local govee/ export folder.
    project_dir = Path(__file__).resolve().parent
    local_govee = project_dir / "govee"
    if local_govee.is_dir() and not (local_govee / "client.py").exists():
        print(
            "Warning: partial local govee/ folder found (failed export leftover).\n"
            "Removing it so the installed govee-python package can load...\n"
        )
        import shutil

        shutil.rmtree(local_govee)

    _force_utf8_write_text()

    # Load the installed console entry point module.
    sys.argv[0] = "govee-sync"
    runpy.run_module("govee.cli", run_name="__main__")


if __name__ == "__main__":
    main()
