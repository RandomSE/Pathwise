"""Enter and leave fullscreen from the candidate home.

Desktop play uses the Arcade window. The page fullscreens the game canvas and
resizes the window to the screen, then restores the windowed size on exit.
"""

from __future__ import annotations

import sys

from pathwise.commonUtils import HEIGHT, WIDTH

_WINDOWED_SIZE = (WIDTH, HEIGHT)


def fullscreen_button_label(active: bool) -> str:
    return "Exit full screen" if active else "Full screen"


def fullscreen_is_active(window, *, document=None) -> bool:
    if document is not None and getattr(document, "fullscreenElement", None):
        return True
    return bool(getattr(window, "fullscreen", False))


def fullscreen_window_size(
    active: bool,
    screen_size: tuple[int, int],
    windowed_size: tuple[int, int],
) -> tuple[int, int]:
    return screen_size if active else windowed_size


def toggle_fullscreen(window, *, document=None, canvas=None) -> None:
    """Enter or leave fullscreen. A browser document fullscreens the canvas."""
    if document is not None:
        if getattr(document, "fullscreenElement", None):
            document.exitFullscreen()
        else:
            target = canvas if canvas is not None else window.canvas
            target.requestFullscreen()
        return
    window.set_fullscreen(not bool(getattr(window, "fullscreen", False)))


def install_browser_fullscreen_resize(
    document,
    *,
    screen_size,
    windowed_size: tuple[int, int],
    set_size,
) -> None:
    """Match the game window to the screen while the canvas is fullscreen."""
    if getattr(document, "_pathwise_fullscreen_resize", False):
        return

    def on_change(_event=None) -> None:
        active = bool(getattr(document, "fullscreenElement", None))
        width, height = fullscreen_window_size(active, screen_size(), windowed_size)
        set_size(width, height)

    document.addEventListener("fullscreenchange", on_change)
    document._pathwise_fullscreen_resize = True


def browser_document():
    """The page document under Pyodide, otherwise None."""
    if sys.platform != "emscripten":
        return None
    return _emscripten_document()  # pragma: no cover


def _emscripten_document():  # pragma: no cover
    import js

    return js.document


def toggle_candidate_fullscreen(window) -> None:
    """Toggle fullscreen for the candidate home on this platform."""
    document = browser_document()
    if document is None:
        toggle_fullscreen(window)
        return
    _toggle_browser_fullscreen(window, document)  # pragma: no cover


def _toggle_browser_fullscreen(window, document) -> None:  # pragma: no cover
    canvas = getattr(window, "canvas", None)
    install_browser_fullscreen_resize(
        document,
        screen_size=_browser_screen_size,
        windowed_size=_WINDOWED_SIZE,
        set_size=window.set_size,
    )
    toggle_fullscreen(window, document=document, canvas=canvas)


def _browser_screen_size() -> tuple[int, int]:  # pragma: no cover
    import js

    return int(js.window.innerWidth), int(js.window.innerHeight)
