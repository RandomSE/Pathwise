"""Browser entry for the Pathwise Pages site.

Pyodide loads this module and calls into the existing game. It does not send mail.
"""

from __future__ import annotations

import json
import sys

_WINDOW = None
_CANVAS_ID = "pathwise-canvas"


def door_state(seed_text: str, name_text: str) -> dict:
    """Name, play, and address flags for the candidate door."""
    from pathwise.pre_game import (
        candidate_name_field_visible,
        candidate_play_button_label,
        candidate_play_disabled,
    )
    from pathwise.session_seed import classify_seed_input, parse_public_share

    raw = str(seed_text)
    parsed = parse_public_share(raw)
    if parsed is not None:
        seed_for_gate = parsed.digit_code
        email = parsed.email or ""
        digit_code = parsed.digit_code
    else:
        seed_for_gate = raw
        email = ""
        digit_code = ""
    seed_state = classify_seed_input(seed_for_gate)
    return {
        "name_visible": candidate_name_field_visible(seed_for_gate),
        "play_disabled": candidate_play_disabled(
            seed_state,
            name_text=name_text,
            recruiter_logged_in=False,
        ),
        "play_label": candidate_play_button_label(seed_state),
        "email": email,
        "digit_code": digit_code,
    }


def door_state_json(seed_text: str, name_text: str) -> str:
    return json.dumps(door_state(seed_text, name_text))


def modifier_choices_json() -> str:
    from pathwise.modifiers.registry import MODIFIER_CATALOG

    choices = [{"id": entry["id"], "title": entry["title"]} for entry in MODIFIER_CATALOG]
    return json.dumps(choices)


def create_share(email: str, rounds: int, preset: str, modifiers_json: str) -> str:
    """Build one pw1 share. The map seed is random inside the current digit code."""
    import random

    from pathwise.session_seed import MAP_SEED_MOD_V9, encode_public_share

    modifiers = json.loads(modifiers_json or "[]")
    map_seed = random.randint(0, MAP_SEED_MOD_V9 - 1)
    return encode_public_share(
        map_seed,
        str(preset),
        int(rounds),
        str(email),
        modifiers=list(modifiers),
    )


def _draw_once(window) -> None:
    view = window.current_view
    if view is not None and hasattr(view, "on_draw"):
        view.on_draw()
    flip = getattr(window, "flip", None)
    if flip is not None:
        flip()


def _mark_frame() -> None:
    if sys.platform != "emscripten":
        return
    from js import document

    status = document.getElementById("boot-status")
    if status is not None:
        status.textContent = "Game frame started."


def _publish_results(window) -> None:
    import main as game
    from analytics.dashboard import render_dashboard_html
    from pathwise.runtime_paths import session_log_path
    from pathwise.session_seed import build_results_mailto, parse_public_share

    log_path = session_log_path()
    if not log_path.is_file():
        return
    payload = json.loads(log_path.read_text(encoding="utf-8"))
    html = render_dashboard_html(payload)
    pasted = str(getattr(window, "_pasted_share", "") or "")
    code = pasted or str(game.session_recruiter_seed_code or "")
    parsed = parse_public_share(code) if code else None
    email = parsed.email if parsed is not None and parsed.email else ""
    name = game.session_candidate_label or ""
    mail_url = ""
    draft = ""
    overflow = False
    if email:
        mail = build_results_mailto(email, name=name, code=code)
        mail_url = mail.url or ""
        draft = mail.draft
        overflow = mail.overflow
    _notify_page(html, email, code, name, mail_url, draft, overflow)


def _notify_page(html, email, code, name, mail_url, draft, overflow) -> None:
    if sys.platform != "emscripten":
        return
    from js import pathwiseSessionFinished

    pathwiseSessionFinished(
        json.dumps(
            {
                "html": html,
                "email": email,
                "code": code,
                "name": name,
                "mailtoUrl": mail_url,
                "draft": draft,
                "overflow": overflow,
            }
        )
    )


def _install_finish(window) -> None:
    original = window._finish_session

    def wrapped() -> None:
        original()
        _publish_results(window)

    window._finish_session = wrapped


def loop_error() -> str:
    """Return the browser loop failure, if it has already stopped."""
    if sys.platform != "emscripten":
        return ""
    import pyglet

    loop = pyglet.app.event_loop
    task = getattr(loop, "_run_task", None)
    if task is None or not task.done():
        return ""
    exc = task.exception()
    if exc is None:
        return ""
    return f"{type(exc).__name__}: {exc}"


def start_window() -> None:
    """Open the existing game on the page canvas and draw a frame."""
    global _WINDOW
    if _WINDOW is not None:
        return
    if sys.platform == "emscripten":
        import pyglet

        pyglet.options.backend = "webgl"
        pyglet.options.pyodide.canvas_id = _CANVAS_ID
        # Patch the draw loop and sprite index upload before the first frame.
        from pathwise.browser_draw import prepare_browser_draw

        prepare_browser_draw()
    from pathwise.pathwise_window import PathwiseWindow

    window = PathwiseWindow(fullscreen=False)
    _install_finish(window)
    window._show_candidate_home()
    _WINDOW = window
    if sys.platform == "emscripten":
        # Arcade's run() passes interval None, and pyglet then skips browser draws.
        import pyglet

        pyglet.app.run(1 / 60)
    else:
        window.run()
    _draw_once(window)
    _mark_frame()


def begin_play(seed_text: str, name_text: str) -> None:
    """Start a candidate session from the page door."""
    state = door_state(seed_text, name_text)
    if state["play_disabled"]:
        raise ValueError("play is disabled")
    from pathwise.pre_game import build_candidate_session_config

    if str(seed_text).strip() == "":
        seed_for_config = ""
    elif state["digit_code"]:
        seed_for_config = state["digit_code"]
    else:
        seed_for_config = str(seed_text)
    config = build_candidate_session_config(
        seed_for_config,
        candidate_label=str(name_text).strip() or None,
    )
    start_window()
    window = _WINDOW
    window._pasted_share = str(seed_text).strip()
    window._request_session_start(config, return_to="candidate")
    _draw_once(window)
