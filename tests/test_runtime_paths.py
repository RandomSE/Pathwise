"""Local session file paths."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pathwise.runtime_paths import (
    car_diagnostics_path,
    dashboard_hint_path,
    open_path_in_browser,
    session_log_path,
    writable_dir,
)


class TestSessionPaths(unittest.TestCase):
    def test_unfrozen_writable_dir_is_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertEqual(writable_dir(frozen=False, cwd=folder), folder)
            self.assertEqual(session_log_path(frozen=False, cwd=folder), folder / "logs.json")
            self.assertEqual(
                car_diagnostics_path(frozen=False, cwd=folder),
                folder / "car_diagnostics.jsonl",
            )
            self.assertEqual(
                dashboard_hint_path(folder / "logs.json"),
                folder / "logs_dashboard.html",
            )

    def test_dashboard_hint_defaults_and_relative_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch("pathwise.runtime_paths.writable_dir", return_value=folder):
                self.assertEqual(
                    dashboard_hint_path(None),
                    folder / "logs_dashboard.html",
                )
        self.assertEqual(
            dashboard_hint_path("logs.json"),
            Path.cwd() / "logs_dashboard.html",
        )

    def test_open_path_in_browser_uses_file_uri(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logs_dashboard.html"
            path.write_text("<html></html>", encoding="utf-8")
            with patch("webbrowser.open") as opened:
                open_path_in_browser(path)
            opened.assert_called_once()
            self.assertTrue(opened.call_args.args[0].startswith("file:"))


if __name__ == "__main__":
    unittest.main()
