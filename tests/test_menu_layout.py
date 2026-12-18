"""Layout overlap checks for menu screens at common resolutions."""

import unittest

from pathwise.menu_layout import (
    layout_candidate,
    layout_vertical_spans,
    layouts_do_not_overlap,
)


class TestMenuLayout(unittest.TestCase):
    def _assert_clean(self, width: int, height: int) -> None:
        candidate = layout_candidate(width, height)
        self.assertTrue(
            layouts_do_not_overlap(layout_vertical_spans(candidate), window_height=height)
        )

    def test_windowed_resolution(self):
        self._assert_clean(800, 600)

    def test_full_hd_resolution(self):
        self._assert_clean(1920, 1080)

    def test_candidate_name_row_is_below_seed_and_overlap_clean(self):
        for width, height in ((800, 600), (1920, 1080)):
            layout = layout_candidate(width, height, show_name=True)
            self.assertGreater(layout.name_field_rect.height, 0)
            self.assertGreater(layout.name_label_top, 0)
            self.assertGreaterEqual(layout.name_field_rect.top, layout.seed_field_rect.bottom)
            self.assertTrue(
                layouts_do_not_overlap(layout_vertical_spans(layout), window_height=height)
            )

    def test_candidate_name_row_omitted_when_hidden(self):
        for width, height in ((800, 600), (1920, 1080)):
            hidden = layout_candidate(width, height, show_name=False)
            shown = layout_candidate(width, height, show_name=True)
            self.assertEqual(hidden.name_field_rect.height, 0)
            self.assertLess(hidden.play_rect.top, shown.play_rect.top)
            self.assertTrue(
                layouts_do_not_overlap(layout_vertical_spans(hidden), window_height=height)
            )

    def test_medium_and_short_windows_still_place_play(self):
        for width, height in ((1280, 800), (640, 480)):
            layout = layout_candidate(width, height, show_name=True)
            self.assertGreater(layout.play_rect.height, 0)
            self.assertGreater(layout.play_rect.top, 0)

    def test_overlap_helper_rejects_collisions_and_footer_overflow(self):
        self.assertFalse(layouts_do_not_overlap([(0, 20), (10, 30)], window_height=600))
        self.assertFalse(layouts_do_not_overlap([(0, 590)], window_height=600))

    def test_short_stack_shrinks_and_pins_to_the_top(self):
        from pathwise.menu_layout import _centered_start, _fit_stack_heights

        fitted = _fit_stack_heights([100, 80], max_height=40, gap=4)
        self.assertLessEqual(sum(fitted) + 4, 40)
        self.assertEqual(_centered_start(100, 80, top_margin=30), 30)


if __name__ == "__main__":
    unittest.main()
