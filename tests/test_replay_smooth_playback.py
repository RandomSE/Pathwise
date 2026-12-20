"""Recruiter replay playback stays continuous between recorded frames."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from analytics.dashboard import render_dashboard_html
from analytics.replay_interpolation import interpolate_car, lerp_replay_frame


def _session():
    return {
        "duration_s": 1.0,
        "outcome": "success",
        "round_index": 1,
        "replay_frames": [
            {
                "t": 0.0,
                "player": {"x": 0, "y": 0, "s": 28},
                "cars": [{"id": 1, "x": 0, "y": 0, "cx": 10, "cy": 8, "w": 20, "h": 12, "ang": 0}],
                "lights": [],
            },
            {
                "t": 1.0,
                "player": {"x": 10, "y": 4, "s": 28},
                "cars": [{"id": 1, "x": 10, "y": 6, "cx": 20, "cy": 14, "w": 20, "h": 12, "ang": 0}],
                "lights": [],
            },
        ],
        "decision_marks": [],
        "risk_marks": [],
        "map_layout": {
            "bounds": {"x": 0, "y": 0, "w": 800, "h": 600},
            "roads": [],
            "start": [0, 0],
            "goal": {"x": 40, "y": 40, "w": 20, "h": 20},
        },
        "car_archetypes": [],
    }


def _extract_function(source: str, name: str) -> str:
    marker = f"function {name}("
    start = source.find(marker)
    if start < 0:
        raise AssertionError(f"missing function {name}")
    brace = source.find("{", start)
    depth = 0
    for index in range(brace, len(source)):
        char = source[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start : index + 1]
    raise AssertionError(f"unterminated function {name}")


def _run_replay_js(html: str, body: str) -> dict:
    script = html.split("<script>", 1)[1].split("</script>", 1)[0]
    names = (
        "lerpNum",
        "lerpAngleDeg",
        "framePairAtTime",
        "lerpReplayFrame",
        "frameAtTime",
        "candidateFocusPoint",
    )
    functions = "\n".join(_extract_function(script, name) for name in names)
    program = f"""
const DATA = {json.dumps({"frames": _session()["replay_frames"], "map_layout": _session()["map_layout"]})};
let playheadT = 0;
let currentFrameIndex = 0;
{functions}
{body}
"""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "replay_smooth.js"
        path.write_text(program, encoding="utf-8")
        completed = subprocess.run(
            ["node", str(path)],
            check=False,
            capture_output=True,
            text=True,
        )
    if completed.returncode != 0:
        raise AssertionError(completed.stderr or completed.stdout)
    return json.loads(completed.stdout)


class TestReplaySmoothPlayback(unittest.TestCase):
    def test_python_lerp_keeps_fractional_positions(self):
        left = {
            "t": 0.0,
            "player": {"x": 0, "y": 0, "s": 28},
            "cars": [{"id": 1, "x": 0, "y": 0, "cx": 4, "cy": 2}],
            "lights": [],
        }
        right = {
            "t": 1.0,
            "player": {"x": 10, "y": 4, "s": 28},
            "cars": [{"id": 1, "x": 10, "y": 6, "cx": 14, "cy": 8}],
            "lights": [],
        }
        mid = lerp_replay_frame(left, right, 0.33, t=0.33)
        self.assertAlmostEqual(mid["player"]["x"], 3.3, places=5)
        self.assertAlmostEqual(mid["player"]["y"], 1.32, places=5)
        car = interpolate_car(left["cars"][0], right["cars"][0], 0.33)
        self.assertAlmostEqual(car["x"], 3.3, places=5)
        self.assertAlmostEqual(car["cx"], 7.3, places=5)

    def test_dashboard_js_interpolates_without_pixel_rounding(self):
        html = render_dashboard_html({"session": _session(), "outcome": "success"})
        result = _run_replay_js(
            html,
            """
playheadT = 0.33;
currentFrameIndex = 0;
const frame = frameAtTime(playheadT);
const focus = candidateFocusPoint();
console.log(JSON.stringify({
  playerX: frame.player.x,
  playerY: frame.player.y,
  carX: frame.cars[0].x,
  focusX: focus.x,
  focusY: focus.y,
}));
""",
        )
        self.assertAlmostEqual(result["playerX"], 3.3, places=5)
        self.assertAlmostEqual(result["playerY"], 1.32, places=5)
        self.assertAlmostEqual(result["carX"], 3.3, places=5)
        self.assertAlmostEqual(result["focusX"], 3.3, places=5)
        self.assertAlmostEqual(result["focusY"], 1.32, places=5)

    def test_follow_camera_tracks_playhead_between_keyframes(self):
        html = render_dashboard_html({"session": _session(), "outcome": "success"})
        result = _run_replay_js(
            html,
            """
const samples = [];
for (let step = 0; step <= 10; step++) {
  playheadT = step / 10;
  currentFrameIndex = playheadT < 0.5 ? 0 : 1;
  const focus = candidateFocusPoint();
  samples.push(focus.x);
}
console.log(JSON.stringify({ samples }));
""",
        )
        samples = result["samples"]
        self.assertEqual(samples[0], 0)
        self.assertAlmostEqual(samples[5], 5.0, places=5)
        self.assertEqual(samples[10], 10)
        deltas = [samples[i] - samples[i - 1] for i in range(1, len(samples))]
        self.assertTrue(all(delta > 0 for delta in deltas))
        self.assertLess(max(deltas) - min(deltas), 1e-6)

    def test_playback_reuses_svg_and_speed_change_keeps_loop(self):
        html = render_dashboard_html({"session": _session(), "outcome": "success"})
        self.assertIn('id="replay-actors"', html)
        self.assertNotIn("scheduleNextFrame", html)
        draw = _extract_function(html, "drawFrame")
        self.assertIn("replay-actors", draw)
        self.assertIn('existing.getAttribute("data-layout-key")', draw)
        self.assertIn("actorsGroup.innerHTML", draw)


if __name__ == "__main__":
    unittest.main()
