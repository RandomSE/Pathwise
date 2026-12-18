"""Browser draw fixes: keep the Pyodide loop alive, and upload sprite indexes as signed ints."""

import asyncio
import unittest
from pathlib import Path
from unittest.mock import patch

from pathwise.browser_draw import (
    install_browser_wait_guard,
    install_signed_index_upload,
    prepare_browser_draw,
)

ROOT = Path(__file__).resolve().parents[1]


class _Ctor:
    def __init__(self, name: str) -> None:
        self.name = name


class _JsArray:
    def __init__(self, name: str, buffer) -> None:
        self.constructor = _Ctor(name)
        self.buffer = buffer


class _Int32Array:
    @staticmethod
    def new(buffer):
        return _JsArray("Int32Array", buffer)


class _TextureModule:
    def __init__(self) -> None:
        self.uploaded = []
        self.to_js = lambda value: value

        module = self

        class WebGLTexture2D:
            def write(self, data, level=0, viewport=None):
                module.uploaded.append(module.to_js(data))

        self.WebGLTexture2D = WebGLTexture2D


class TestBrowserWaitGuard(unittest.TestCase):
    def test_past_schedule_keeps_the_loop_running(self):
        sleeps = []

        class Loop:
            async def wait(self, timeout):
                raise ValueError("Can't schedule in the past")

        async def sleep(delay):
            sleeps.append(delay)

        install_browser_wait_guard(Loop, sleep=sleep)
        asyncio.run(Loop().wait(1 / 60))
        self.assertEqual(sleeps, [0])

    def test_other_wait_errors_still_raise(self):
        class Loop:
            async def wait(self, timeout):
                raise ValueError("clock failed")

        install_browser_wait_guard(Loop, sleep=self._unused_sleep)
        with self.assertRaises(ValueError):
            asyncio.run(Loop().wait(1 / 60))

    def test_wait_guard_installs_once(self):
        sleeps = []

        class Loop:
            async def wait(self, timeout):
                raise ValueError("Can't schedule in the past")

        async def sleep(delay):
            sleeps.append(delay)

        install_browser_wait_guard(Loop, sleep=sleep)
        install_browser_wait_guard(Loop, sleep=sleep)
        asyncio.run(Loop().wait(1 / 60))
        self.assertEqual(sleeps, [0])

    async def _unused_sleep(self, delay):
        raise AssertionError(delay)


class TestSignedIndexUpload(unittest.TestCase):
    def test_uint32_index_is_uploaded_as_int32(self):
        module = _TextureModule()
        install_signed_index_upload(module, "INT", _Int32Array)
        sprite = module.WebGLTexture2D()
        sprite._type = "INT"
        raw = _JsArray("Uint32Array", b"indexes")
        sprite.write(raw)
        uploaded = module.uploaded[0]
        self.assertEqual(uploaded.constructor.name, "Int32Array")
        self.assertEqual(uploaded.buffer, b"indexes")

    def test_non_index_textures_keep_their_array_type(self):
        module = _TextureModule()
        install_signed_index_upload(module, "INT", _Int32Array)
        sprite = module.WebGLTexture2D()
        sprite._type = "FLOAT"
        raw = _JsArray("Float32Array", b"positions")
        sprite.write(raw)
        self.assertEqual(module.uploaded[0].constructor.name, "Float32Array")

    def test_signed_array_stays_signed_and_install_is_once(self):
        module = _TextureModule()
        install_signed_index_upload(module, "INT", _Int32Array)
        install_signed_index_upload(module, "INT", _Int32Array)
        sprite = module.WebGLTexture2D()
        sprite._type = "INT"
        raw = _JsArray("Int32Array", b"already")
        sprite.write(raw)
        self.assertEqual(module.uploaded[0].constructor.name, "Int32Array")
        self.assertEqual(module.uploaded[0].buffer, b"already")


class TestPrepareBrowserDraw(unittest.TestCase):
    def test_desktop_does_not_install(self):
        calls = []
        with patch("pathwise.browser_draw.sys.platform", "win32"), patch(
            "pathwise.browser_draw.install_pages_draw_fixes",
            lambda: calls.append("install"),
        ):
            prepare_browser_draw()
        self.assertEqual(calls, [])

    def test_emscripten_installs(self):
        calls = []
        with patch("pathwise.browser_draw.sys.platform", "emscripten"), patch(
            "pathwise.browser_draw.install_pages_draw_fixes",
            lambda: calls.append("install"),
        ):
            prepare_browser_draw()
        self.assertEqual(calls, ["install"])

    def test_boot_prepares_draw_before_the_browser_loop(self):
        text = (ROOT / "pages" / "boot.py").read_text(encoding="utf-8")
        start = text.index("def start_window")
        prepare = text.index("prepare_browser_draw", start)
        run = text.index("pyglet.app.run", start)
        self.assertLess(prepare, run)
