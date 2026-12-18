"""Resolution-aware menu layout for the candidate play screen."""

from __future__ import annotations

from dataclasses import dataclass

from pathwise.geom import Rect

MENU_FOOTER_HEIGHT = 28


def _gap(height: int) -> int:
    return max(10, height // 52)


def _compact_scale(height: int) -> float:
    if height >= 960:
        return 1.0
    if height >= 720:
        return 0.88
    if height >= 600:
        return 0.66
    return max(0.58, height / 960)


def _fit_stack_heights(heights: list[int], *, max_height: int, gap: int) -> list[int]:
    total = sum(heights) + gap * max(0, len(heights) - 1)
    if total <= max_height:
        return heights
    scale = max_height / total
    fitted = [max(14, int(h * scale)) for h in heights]
    while sum(fitted) + gap * max(0, len(fitted) - 1) > max_height:
        tallest = max(range(len(fitted)), key=lambda i: fitted[i])
        if fitted[tallest] <= 14:
            break
        fitted[tallest] -= 1
    return fitted


def _scaled(value: int, height: int) -> int:
    return max(24, int(round(value * _compact_scale(height))))


def _centered_start(height: int, stack_height: int, *, top_margin: int) -> int:
    bottom_margin = MENU_FOOTER_HEIGHT + 8
    available = height - top_margin - bottom_margin
    if stack_height >= available:
        return top_margin
    return top_margin + (available - stack_height) // 2


def _stack_tops(start: int, heights: list[int], gap: int) -> list[int]:
    tops: list[int] = []
    y = start
    for index, block_h in enumerate(heights):
        tops.append(y)
        y += block_h
        if index < len(heights) - 1:
            y += gap
    return tops


@dataclass(frozen=True)
class CandidateLayout:
    title_top: int
    subtitle_top: int
    error_label_top: int
    seed_label_top: int
    seed_field_rect: Rect
    paste_rect: Rect
    name_label_top: int
    name_field_rect: Rect
    play_rect: Rect
    configure_rect: Rect


def layout_candidate(
    width: int,
    height: int,
    *,
    show_name: bool = True,
) -> CandidateLayout:
    cx = width // 2
    gap = _gap(height)
    scale = _compact_scale(height)
    title_top = max(32, int(height * 0.065))
    subtitle_top = title_top + _scaled(52, height)
    error_h = _scaled(22, height)
    label_h = _scaled(20, height)
    seed_h = _scaled(44, height)
    name_h = _scaled(40, height)
    play_h = _scaled(48, height)
    configure_h = _scaled(40, height)
    top_margin = subtitle_top + int(24 * scale)
    bottom_margin = MENU_FOOTER_HEIGHT + 8
    max_height = max(80, height - top_margin - bottom_margin)
    blocks: list[int] = [error_h, label_h, seed_h]
    if show_name:
        blocks.extend([label_h, name_h])
    blocks.extend([play_h, configure_h])
    block_heights = _fit_stack_heights(blocks, max_height=max_height, gap=gap)
    stack_h = sum(block_heights) + gap * max(0, len(block_heights) - 1)
    start = max(_centered_start(height, stack_h, top_margin=top_margin), top_margin)
    tops = _stack_tops(start, block_heights, gap)
    seed_top = tops[2]
    if show_name:
        name_label_top = tops[3] + block_heights[3] // 2
        name_top = tops[4]
        name_h_fit = block_heights[4]
        play_top = tops[5]
        configure_top = tops[6]
        play_h_fit = block_heights[5]
        configure_h_fit = block_heights[6]
    else:
        name_label_top = 0
        name_top = 0
        name_h_fit = 0
        play_top = tops[3]
        configure_top = tops[4]
        play_h_fit = block_heights[3]
        configure_h_fit = block_heights[4]
    return CandidateLayout(
        title_top=title_top,
        subtitle_top=subtitle_top,
        error_label_top=tops[0] + block_heights[0] // 2,
        seed_label_top=tops[1] + block_heights[1] // 2,
        seed_field_rect=Rect(cx - 210, seed_top, 268, block_heights[2]),
        paste_rect=Rect(cx + 70, seed_top, 80, block_heights[2]),
        name_label_top=name_label_top,
        name_field_rect=Rect(cx - 210, name_top, 420 if show_name else 0, name_h_fit),
        play_rect=Rect(cx - 120, play_top, 240, play_h_fit),
        configure_rect=Rect(cx - 120, configure_top, 240, configure_h_fit),
    )


def layout_vertical_spans(
    layout: CandidateLayout,
) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    if isinstance(layout, CandidateLayout):
        spans.extend(
            [
                (layout.title_top - 20, layout.title_top + 20),
                (layout.subtitle_top - 14, layout.subtitle_top + 14),
                (layout.error_label_top - 11, layout.error_label_top + 11),
                (layout.seed_label_top - 11, layout.seed_label_top + 11),
                (layout.seed_field_rect.top, layout.seed_field_rect.bottom),
            ]
        )
        if layout.name_field_rect.height > 0:
            spans.extend(
                [
                    (layout.name_label_top - 11, layout.name_label_top + 11),
                    (layout.name_field_rect.top, layout.name_field_rect.bottom),
                ]
            )
        spans.extend(
            [
                (layout.play_rect.top, layout.play_rect.bottom),
                (layout.configure_rect.top, layout.configure_rect.bottom),
            ]
        )
        return spans


def layouts_do_not_overlap(spans: list[tuple[int, int]], *, window_height: int) -> bool:
    ordered = sorted(spans, key=lambda span: span[0])
    for (_, bottom_a), (top_b, _) in zip(ordered, ordered[1:]):
        if bottom_a > top_b:
            return False
    if ordered and ordered[-1][1] > window_height - MENU_FOOTER_HEIGHT:
        return False
    return True
