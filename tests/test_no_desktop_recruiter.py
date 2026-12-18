"""Desktop recruiter setup is not part of Pages or local play."""

import unittest

import pathwise.menu_layout as menu_layout
import pathwise.pre_game as pre_game
from pathwise.pathwise_window import PathwiseWindow


class TestNoDesktopRecruiterSetup(unittest.TestCase):
    def test_recruiter_config_screen_is_gone(self):
        self.assertFalse(hasattr(pre_game, "RecruiterConfigView"))
        self.assertFalse(hasattr(pre_game, "PreGameMenuView"))
        self.assertFalse(hasattr(menu_layout, "layout_recruiter"))
        self.assertFalse(hasattr(menu_layout, "RecruiterLayout"))
        self.assertFalse(hasattr(PathwiseWindow, "_show_recruiter_config"))
        self.assertFalse(hasattr(PathwiseWindow, "_on_recruiter_start"))

    def test_session_cannot_return_to_recruiter_setup(self):
        window = PathwiseWindow.__new__(PathwiseWindow)
        config = pre_game.SessionConfig(preset="normal")
        with self.assertRaises(ValueError):
            window._request_session_start(config, return_to="recruiter")
