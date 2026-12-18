"""Keep Pathwise frames rendering in the browser.

Arcade's WebGL sprite batch stores draw order in a signed integer texture.
The index array is unsigned, and Pyodide uploads that as a Uint32Array.
WebGL rejects the upload, the index stays zero, and only the first sprite
in each batch is drawn. The player, later cars, and the other signal bulbs
disappear.

Pyglet's browser wait uses asyncio.wait_for. After a slow frame, Pyodide
raises ValueError: Can't schedule in the past. That exception ends the draw
loop, so the canvas stays on the last frame.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable
from typing import Any


def install_browser_wait_guard(loop_cls, sleep: Callable[..., Any] | None = None) -> None:
    """Keep the pyglet browser loop running when Pyodide rejects a past timeout."""
    current = loop_cls.wait
    if getattr(current, "_pathwise_past_guard", False):
        return
    pause = asyncio.sleep if sleep is None else sleep

    async def wait(self, timeout):
        try:
            await current(self, timeout)
        except ValueError as exc:
            if "past" not in str(exc):
                raise
            await pause(0)

    wait._pathwise_past_guard = True  # type: ignore[attr-defined]
    loop_cls.wait = wait


def install_signed_index_upload(texture_module, int_type, int32_array) -> None:
    """Upload unsigned sprite indexes as signed int32 for WebGL R32I textures."""
    texture_cls = texture_module.WebGLTexture2D
    current = texture_cls.write
    if getattr(current, "_pathwise_signed_index", False):
        return
    real_to_js = texture_module.to_js

    def write(self, data, level=0, viewport=None):
        if getattr(self, "_type", None) != int_type:
            return current(self, data, level, viewport)

        def signed_to_js(value):
            js_value = real_to_js(value)
            name = getattr(getattr(js_value, "constructor", None), "name", "")
            if name == "Uint32Array":
                return int32_array.new(js_value.buffer)
            return js_value

        texture_module.to_js = signed_to_js
        try:
            return current(self, data, level, viewport)
        finally:
            texture_module.to_js = real_to_js

    write._pathwise_signed_index = True  # type: ignore[attr-defined]
    texture_cls.write = write


def prepare_browser_draw() -> None:
    """Install the browser draw fixes when the page is running under Pyodide."""
    if sys.platform != "emscripten":
        return
    install_pages_draw_fixes()


def install_pages_draw_fixes() -> None:  # pragma: no cover
    """Bind the fixes to the pyglet and Arcade objects shipped on the page.

    Desktop pytest has no WebGL backend and no Pyodide `js` module.
    """
    import arcade.gl.backends.webgl.texture as texture_module
    import pyglet.app.async_app as async_app
    from arcade.gl import enums
    from js import Int32Array

    install_browser_wait_guard(async_app.AsyncPlatformEventLoop)
    install_signed_index_upload(texture_module, enums.INT, Int32Array)
