"""Coverage for analytics.dashboard HTML builder and CLI."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from analytics.dashboard import build_dashboard_html, main, render_dashboard_html


def _minimal_session(outcome="success"):
    return {
        "duration_s": 12.5,
        "outcome": outcome,
        "round_index": 1,
        "replay_frames": [{"t": 0, "cars": []}],
        "decision_marks": [{"t": 1, "action": "risk_event", "risk": True}],
        "risk_marks": [],
        "map_layout": {"roads": [{"x": 0}]},
        "car_archetypes": [],
    }


class TestBuildDashboardHtml(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.session_path = Path(self.tmpdir) / "logs.json"

    def _write(self, payload):
        self.session_path.write_text(json.dumps(payload), encoding="utf-8")

    def test_replay_includes_spawn_route_hint_when_generation_present(self):
        self._write(
            {
                "session": {
                    **_minimal_session(),
                    "map_layout": {
                        "roads": [],
                        "start": [120, 340],
                        "goal": {"x": 500, "y": 80, "w": 40, "h": 40},
                        "generation": {
                            "spawn_edge": "left",
                            "goal_edge": "right",
                        },
                    },
                },
                "outcome": "success",
            }
        )
        out = build_dashboard_html(self.session_path, output_path=Path(self.tmpdir) / "route.html")
        html = Path(out).read_text(encoding="utf-8")
        self.assertIn("gen.spawn_edge", html)
        self.assertIn("gen.goal_edge", html)
        self.assertIn("stroke-dasharray", html)
        self.assertIn("${start[0]}", html)

    def test_single_session_payload(self):
        self._write({"session": _minimal_session(), "outcome": "success"})
        out = build_dashboard_html(self.session_path, output_path=Path(self.tmpdir) / "out.html")
        html = Path(out).read_text(encoding="utf-8")
        self.assertIn("<html", html.lower())
        self.assertIn("Pathwise", html)
        self.assertIn("decision_tempo_live_counts", html)
        self.assertNotIn(
            "Face-valid in-game behavior only. Not construct validity. "
            "Not criterion validity. Target similarity is not a job-performance "
            "prediction.",
            html,
        )
        self.assertNotIn(
            "This tool is not authorized for employment decisions until a "
            "fairness review on real applicants exists.",
            html,
        )
        self.assertNotIn("validity-banner", html)
        self.assertNotIn("employment-banner", html)

    def test_multi_round_payload(self):
        self._write(
            {
                "rounds": [
                    {"round": 1, "outcome": "collision", "session": _minimal_session("collision")},
                    {"round": 2, "outcome": "success", "session": _minimal_session("success")},
                ]
            }
        )
        out = build_dashboard_html(self.session_path)
        self.assertTrue(Path(out).is_file())

    def test_legacy_flat_session(self):
        sess = _minimal_session()
        self._write(sess)
        out = build_dashboard_html(self.session_path)
        self.assertTrue(Path(out).exists())

    def test_spectate_metadata_forwarded(self):
        self._write({"session": _minimal_session()})
        out = build_dashboard_html(
            self.session_path,
            spectate_anomalies=[{"kind": "stall"}],
            spectate_metrics={"frames": 1},
        )
        html = Path(out).read_text(encoding="utf-8")
        self.assertIn("stall", html)

    def test_default_output_path(self):
        self._write({"session": _minimal_session()})
        out = build_dashboard_html(self.session_path)
        self.assertTrue(str(out).endswith("_dashboard.html"))


class TestRenderDashboardHtml(unittest.TestCase):
    def test_dict_payload_returns_html_without_a_path(self):
        payload = {"session": _minimal_session(), "outcome": "success"}
        html = render_dashboard_html(payload)
        self.assertIsInstance(html, str)
        self.assertIn("<html", html.lower())
        self.assertIn("Pathwise", html)
        self.assertIn("decision_tempo_live_counts", html)
        self.assertIn('"authorized_for_employment_decisions": false', html)
        self.assertIn('"construct_validity": false', html)
        self.assertIn('"criterion_validity": false', html)
        self.assertIn('"predicts_job_performance": false', html)
        self.assertNotIn('"authorized_for_employment_decisions": true', html)
        self.assertIn("Scores describe in-game Pathwise session behavior.", html)
        self.assertNotIn(
            "This tool is not authorized for employment decisions until a "
            "fairness review on real applicants exists.",
            html,
        )

    def test_path_builder_matches_in_memory_html(self):
        payload = {"session": _minimal_session(), "outcome": "success"}
        html = render_dashboard_html(payload)
        with tempfile.TemporaryDirectory() as tmp:
            session_path = Path(tmp) / "logs.json"
            session_path.write_text(json.dumps(payload), encoding="utf-8")
            out = build_dashboard_html(session_path, output_path=Path(tmp) / "out.html")
            self.assertTrue(Path(out).is_file())
            self.assertEqual(Path(out).read_text(encoding="utf-8"), html)


class TestDashboardMain(unittest.TestCase):
    def test_main_missing_file(self):
        with patch("sys.argv", ["dashboard", "missing_file.json"]):
            self.assertEqual(main(), 1)

    def test_main_writes_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "logs.json"
            path.write_text(json.dumps({"session": _minimal_session()}), encoding="utf-8")
            out = Path(tmp) / "custom.html"
            with patch("sys.argv", ["dashboard", str(path), "-o", str(out)]):
                self.assertEqual(main(), 0)
            self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
