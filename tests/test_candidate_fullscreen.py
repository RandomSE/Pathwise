"""Candidate home can enter and leave fullscreen on the desktop and on the page."""

import unittest
from unittest.mock import MagicMock

import arcade

from pathwise.candidate_fullscreen import (
    browser_document,
    fullscreen_button_label,
    fullscreen_is_active,
    fullscreen_window_size,
    install_browser_fullscreen_resize,
    toggle_fullscreen,
)
from pathwise.commonUtils import HEIGHT, WIDTH
from pathwise.pre_game import CandidateHomeView
from tests.test_pre_game_coverage import ArcadeMenuTestCase


class TestFullscreenHelpers(unittest.TestCase):
    def test_desktop_toggle_enters_and_leaves(self):
        window = MagicMock()
        window.fullscreen = False
        toggle_fullscreen(window)
        window.set_fullscreen.assert_called_once_with(True)
        window.fullscreen = True
        toggle_fullscreen(window)
        window.set_fullscreen.assert_called_with(False)

    def test_browser_toggle_uses_the_canvas(self):
        window = MagicMock()
        canvas = MagicMock()
        document = MagicMock()
        document.fullscreenElement = None
        toggle_fullscreen(window, document=document, canvas=canvas)
        canvas.requestFullscreen.assert_called_once_with()
        window.set_fullscreen.assert_not_called()
        document.fullscreenElement = canvas
        toggle_fullscreen(window, document=document, canvas=canvas)
        document.exitFullscreen.assert_called_once_with()
        document.fullscreenElement = None
        toggle_fullscreen(window, document=document)
        window.canvas.requestFullscreen.assert_called_once_with()

    def test_label_and_active_flag(self):
        window = MagicMock()
        window.fullscreen = False
        self.assertFalse(fullscreen_is_active(window))
        self.assertEqual(fullscreen_button_label(False), "Full screen")
        window.fullscreen = True
        self.assertTrue(fullscreen_is_active(window))
        self.assertEqual(fullscreen_button_label(True), "Exit full screen")
        document = MagicMock()
        document.fullscreenElement = object()
        window.fullscreen = False
        self.assertTrue(fullscreen_is_active(window, document=document))

    def test_resize_follows_the_browser_fullscreen_element(self):
        sizes = []

        class Document:
            def __init__(self) -> None:
                self.fullscreenElement = None
                self._pathwise_fullscreen_resize = False
                self.listeners = {}

            def addEventListener(self, name, callback) -> None:
                self.listeners[name] = callback

        document = Document()
        install_browser_fullscreen_resize(
            document,
            screen_size=lambda: (1280, 720),
            windowed_size=(WIDTH, HEIGHT),
            set_size=lambda width, height: sizes.append((width, height)),
        )
        document.fullscreenElement = object()
        document.listeners["fullscreenchange"](None)
        document.fullscreenElement = None
        document.listeners["fullscreenchange"](None)
        install_browser_fullscreen_resize(
            document,
            screen_size=lambda: (1, 1),
            windowed_size=(WIDTH, HEIGHT),
            set_size=lambda width, height: sizes.append((width, height)),
        )
        self.assertEqual(sizes, [(1280, 720), (WIDTH, HEIGHT)])
        self.assertEqual(fullscreen_window_size(True, (1280, 720), (WIDTH, HEIGHT)), (1280, 720))

    def test_browser_document_is_absent_on_desktop(self):
        self.assertIsNone(browser_document())


class TestCandidateHomeFullscreen(ArcadeMenuTestCase):
    def test_button_and_f11_toggle_without_starting_play(self):
        view = CandidateHomeView()
        view.on_show_view()
        view.window.fullscreen = False
        self.assertGreater(view.fullscreen_rect.width, 0)
        view.on_mouse_press(
            view.fullscreen_rect.centerx,
            view.window.height - view.fullscreen_rect.centery,
            arcade.MOUSE_BUTTON_LEFT,
            0,
        )
        view.window.set_fullscreen.assert_called_once_with(True)
        self.assertFalse(view._done)
        view.window.fullscreen = True
        view.on_key_press(arcade.key.F11, 0)
        view.window.set_fullscreen.assert_called_with(False)
        self.assertFalse(view._done)
        self.assertEqual(view.seed_text, "")
