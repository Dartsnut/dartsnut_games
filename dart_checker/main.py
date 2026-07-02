from __future__ import annotations

import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

try:
    import numpy as np
except ModuleNotFoundError:  # pragma: no cover - runtime dependency on device
    np = None

try:
    import pygame
except ModuleNotFoundError:  # pragma: no cover - runtime dependency on device
    pygame = None

try:
    from pydartsnut import Dartsnut
except ModuleNotFoundError:  # pragma: no cover - runtime dependency on device
    Dartsnut = None


SCREEN_WIDTH = 128
SCREEN_HEIGHT = 160
# Dart grid and “main surface” content area (top square); may be shorter than full window height.
MAIN_SURFACE = 128
# Lower strip below main surface (hardware “lower surface”): 64×32, left-aligned.
LOWER_SURFACE_W = 64
LOWER_SURFACE_H = 32
LOWER_SURFACE_X = 0
LOWER_SURFACE_Y = MAIN_SURFACE
FPS = 60
TITLE_FONT_SIZE = 13
BODY_FONT_SIZE = 10
DART_CHECK_FONT_SIZE = 8
LOWER_SURFACE_FONT_SIZE = 6
BASE_DIR = Path(__file__).resolve().parent
BUNDLED_FONT_PATH = BASE_DIR / "assets" / "font.ttf"


# 12draw-compatible color semantics.
# For 0-based dart index: [blue, red, green, yellow] by modulo 4.
COLOR_BY_MOD = {
    0: "blue",
    1: "red",
    2: "green",
    3: "yellow",
}

COLOR_BG_RGB = {
    "blue": (20, 50, 170),
    "red": (170, 30, 30),
    "green": (40, 150, 50),
    "yellow": (230, 200, 40),
}

# Twelve-slot grid: 4×3 cells in the upper part of the MAIN_SURFACE×MAIN_SURFACE region;
# bottom band shows a mode-specific prompt.
DART_GRID_COLS = 4
DART_GRID_ROWS = 3

# Bullet check: same layout as dart check; single hue per state (no per-slot colors).
BULLET_CELL_UNLIT_RGB = (72, 16, 20)
BULLET_CELL_LIT_RGB = (130, 220, 130)


def dart_cell_fill_rgb(base: Tuple[int, int, int], lit: bool) -> Tuple[int, int, int]:
    """Full color when lit; muted same-hue fill when waiting for a hit."""
    if lit:
        return base
    r, g, b = base
    return (int(r * 0.38 + 12), int(g * 0.38 + 12), int(b * 0.38 + 12))


def build_grouped_dart_targets() -> List[int]:
    """Return dart indices 1..12 grouped by color."""
    return [1, 5, 9, 2, 6, 10, 3, 7, 11, 4, 8, 12]


def color_to_indices_map() -> Dict[str, List[int]]:
    return {
        "blue": [1, 5, 9],
        "red": [2, 6, 10],
        "green": [3, 7, 11],
        "yellow": [4, 8, 12],
    }


def dart_color_name(dart_index: int) -> str:
    """Map 1-based dart index to color name using 12draw semantics."""
    return COLOR_BY_MOD[(dart_index - 1) % 4]


def candidate_dart_indices(raw_index: int) -> Tuple[int, ...]:
    """Map hit payload to exactly one 1-based dart index (no duplicate cells)."""
    # Primary: 0-based payloads 0..11 → darts 1..12 (avoids e.g. raw 11 lighting both 11 and 12).
    if 0 <= raw_index <= 11:
        return (raw_index + 1,)
    # Some stacks still report dart 12 as literal 12 (1-based).
    if raw_index == 12:
        return (12,)
    return (raw_index,)


def display_dart_index(dart_index: int) -> int:
    """Convert internal 1-based dart IDs to the zero-based labels shown onscreen."""
    return dart_index - 1


def display_dart_indices_text(dart_indices: Sequence[int]) -> str:
    if not dart_indices:
        return "-"
    return ",".join(str(display_dart_index(x)) for x in dart_indices)


def bullet_summary_missing_lines(missing: List[int], row_count: int = 3) -> List[str]:
    """Split comma-separated missing slot list across up to `row_count` balanced lines."""
    if not missing:
        return ["-"]
    n = len(missing)
    q, r = divmod(n, row_count)
    sizes = [q + (1 if i < r else 0) for i in range(row_count)]
    lines: List[str] = []
    start = 0
    for sz in sizes:
        if sz:
            lines.append(display_dart_indices_text(missing[start : start + sz]))
            start += sz
    return lines


@dataclass
class DartCheckerStateMachine:
    mode: Optional[str] = None
    color_order: List[str] = field(
        default_factory=lambda: ["blue", "red", "green", "yellow"]
    )
    color_to_indices: Dict[str, List[int]] = field(default_factory=color_to_indices_map)
    detected_bullets: Set[int] = field(default_factory=set)
    detected_darts: Set[int] = field(default_factory=set)
    screen: str = "mode_select"

    def reset(self) -> None:
        self.mode = None
        self.detected_bullets.clear()
        self.detected_darts.clear()
        self.screen = "mode_select"

    def start_mode(self, mode: str) -> None:
        self.mode = mode
        if mode == "bullet":
            self.detected_bullets.clear()
            self.screen = "bullet_check"
        else:
            self.detected_darts.clear()
            self.screen = "dart_check"

    def handle_bullet_hits(self, dart_hits: Sequence[Tuple[int, int, int]]) -> None:
        if self.mode != "bullet" or self.screen != "bullet_check":
            return
        for hit in dart_hits:
            raw_index = int(hit[0])
            for candidate in candidate_dart_indices(raw_index):
                if 1 <= candidate <= 12:
                    self.detected_bullets.add(candidate)

    def bullet_check_complete(self) -> bool:
        return len(self.detected_bullets) == 12

    def confirm_bullet_check(self) -> None:
        # A always finishes the bullet check (summary shows missing slots); unlike dart A, no 12/12 gate.
        if self.mode == "bullet" and self.screen == "bullet_check":
            self.screen = "summary"

    def dart_check_complete(self) -> bool:
        return len(self.detected_darts) == 12

    def handle_dart_hits(self, dart_hits: Sequence[Tuple[int, int, int]]) -> None:
        if self.mode != "dart" or self.screen != "dart_check":
            return
        for hit in dart_hits:
            raw_index = int(hit[0])
            for candidate in candidate_dart_indices(raw_index):
                if 1 <= candidate <= 12:
                    self.detected_darts.add(candidate)

    def confirm_dart_check(self) -> None:
        # A finishes dart check (summary shows per-color missing); same idea as bullet A.
        if self.mode == "dart" and self.screen == "dart_check":
            self.screen = "summary"

    def summary_lines(self) -> List[str]:
        if self.mode == "bullet":
            missing = sorted(set(range(1, 13)) - self.detected_bullets)
            if not missing:
                return ["missing", "-"]
            return ["missing"] + bullet_summary_missing_lines(missing)

        lines = ["missing index"]
        for color in self.color_order:
            expected = set(self.color_to_indices[color])
            missing = sorted(expected - self.detected_darts)
            missing_text = display_dart_indices_text(missing)
            lines.append(f"{color}: {missing_text}")
        return lines


class DartCheckerGame:
    def __init__(self) -> None:
        if np is None or pygame is None or Dartsnut is None:
            raise RuntimeError(
                "dart_checker requires numpy, pygame, and pydartsnut on target hardware."
            )
        self.engine = Dartsnut()
        self.machine = DartCheckerStateMachine()
        self.mode_cursor = "dart"

        pygame.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Dart Checker")
        self.clock = pygame.time.Clock()
        self.running = True

    def run(self) -> None:
        while self.running:
            self.clock.tick(FPS)
            self._handle_pygame_events()
            button_events = self.engine.get_button_events()
            dart_hits = self.engine.get_dart_hits()
            self._update(button_events, dart_hits)
            self._render()
            pygame.display.flip()
            self.engine.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
            )

        pygame.quit()
        sys.exit()

    def _handle_pygame_events(self) -> None:
        for event in pygame.event.get([pygame.QUIT]):
            if event.type == pygame.QUIT:
                self.running = False

    def _update(
        self,
        button_events: Dict[str, bool],
        dart_hits: Sequence[Tuple[int, int, int]],
    ) -> None:
        btn_a = bool(button_events.get("btn_a"))
        btn_up = bool(button_events.get("btn_up"))
        btn_down = bool(button_events.get("btn_down"))

        if self.machine.screen == "mode_select":
            if btn_up or btn_down:
                self.mode_cursor = "dart" if self.mode_cursor == "bullet" else "bullet"
            if btn_a:
                self.machine.start_mode(self.mode_cursor)
            return

        if self.machine.screen == "bullet_check":
            self.machine.handle_bullet_hits(dart_hits)
            if btn_a:
                self.machine.confirm_bullet_check()
            return

        if self.machine.screen == "dart_check":
            self.machine.handle_dart_hits(dart_hits)
            if btn_a:
                self.machine.confirm_dart_check()
            return

        if self.machine.screen == "summary" and btn_a:
            self.machine.reset()
            self.mode_cursor = "dart"

    def _render(self) -> None:
        self.screen.fill((0, 0, 0))
        title_font = self._font(TITLE_FONT_SIZE)
        mode_title_font = self._font(11)
        body_font = self._font(BODY_FONT_SIZE)
        title_step = title_font.get_linesize() + 1
        body_step = body_font.get_linesize() + 2

        if self.machine.screen == "mode_select":
            self._draw_line(mode_title_font, 4, "dart checker")
            self._draw_line(body_font, 4 + title_step + 4, "up/down: mode")
            bullet = ">" if self.mode_cursor == "bullet" else " "
            dart = ">" if self.mode_cursor == "dart" else " "
            self._draw_line(body_font, 4 + title_step + 4 + body_step * 2, f"{dart} dart check")
            self._draw_line(body_font, 4 + title_step + 4 + body_step * 3, f"{bullet} bullet check")
            self._draw_centered_line(body_font, 114, "a to continue")
            return

        if self.machine.screen == "bullet_check":
            self._draw_twelve_slot_grid(self._font(DART_CHECK_FONT_SIZE), bullet_mode=True)
            return

        if self.machine.screen == "dart_check":
            self._draw_twelve_slot_grid(self._font(DART_CHECK_FONT_SIZE), bullet_mode=False)
            return

        self._draw_line(title_font, 4, "summary")
        y = 4 + title_step + 3
        for line in self.machine.summary_lines():
            row_color = (255, 255, 255)
            if line.startswith("blue:"):
                row_color = (90, 140, 255)
            elif line.startswith("red:"):
                row_color = (255, 110, 110)
            elif line.startswith("green:"):
                row_color = (120, 230, 120)
            elif line.startswith("yellow:"):
                row_color = (255, 230, 120)
            self._draw_line(body_font, y, line, color=row_color)
            y += body_step + 1
        self._draw_centered_line(body_font, 136, "a: home", center_width=64)

    def _draw_twelve_slot_grid(self, label_font: pygame.font.Font, bullet_mode: bool) -> None:
        assert pygame is not None
        detected = self.machine.detected_bullets if bullet_mode else self.machine.detected_darts
        line_h = label_font.get_linesize()
        prompt_zone_h = line_h * 2 + 6
        grid_h = MAIN_SURFACE - prompt_zone_h
        for row in range(DART_GRID_ROWS):
            for col in range(DART_GRID_COLS):
                slot = row * DART_GRID_COLS + col + 1
                left = col * MAIN_SURFACE // DART_GRID_COLS
                right = (col + 1) * MAIN_SURFACE // DART_GRID_COLS
                top = row * grid_h // DART_GRID_ROWS
                bottom = (row + 1) * grid_h // DART_GRID_ROWS
                rect = pygame.Rect(left, top, right - left, bottom - top)
                lit = slot in detected
                if bullet_mode:
                    fill = BULLET_CELL_LIT_RGB if lit else BULLET_CELL_UNLIT_RGB
                    label_color = (20, 20, 20) if lit else (245, 240, 240)
                else:
                    cname = dart_color_name(slot)
                    base = COLOR_BG_RGB[cname]
                    fill = dart_cell_fill_rgb(base, lit)
                    label_color = (255, 255, 255)
                    if lit and cname in ("green", "yellow"):
                        label_color = (24, 24, 24)
                    elif not lit and cname in ("green", "yellow"):
                        label_color = (220, 220, 220)
                pygame.draw.rect(self.screen, fill, rect)
                surf = label_font.render(str(display_dart_index(slot)), False, label_color)
                self.screen.blit(
                    surf,
                    (
                        rect.x + (rect.w - surf.get_width()) // 2,
                        rect.y + (rect.h - surf.get_height()) // 2,
                    ),
                )
        pygame.draw.rect(
            self.screen, (0, 0, 0), (0, grid_h, MAIN_SURFACE, prompt_zone_h)
        )
        y_prompt = grid_h + 3
        if bullet_mode:
            prompt_a, prompt_b = "put all your", "bullets on screen"
        else:
            prompt_a, prompt_b = "put all your", "darts on screen"
        self._draw_centered_line(label_font, y_prompt, prompt_a, center_width=MAIN_SURFACE)
        self._draw_centered_line(
            label_font, y_prompt + line_h + 1, prompt_b, center_width=MAIN_SURFACE
        )
        self._draw_lower_surface_hint()

    def _draw_lower_surface_hint(self) -> None:
        assert pygame is not None
        rect = pygame.Rect(
            LOWER_SURFACE_X, LOWER_SURFACE_Y, LOWER_SURFACE_W, LOWER_SURFACE_H
        )
        pygame.draw.rect(self.screen, (0, 0, 0), rect)
        hint_font = self._font(LOWER_SURFACE_FONT_SIZE)
        full = hint_font.render("press a when done", False, (255, 255, 255))
        if full.get_width() <= LOWER_SURFACE_W - 2:
            line_strs = ("press a when done",)
        else:
            line_strs = ("press a", "when done")
        surfs = [hint_font.render(s, False, (255, 255, 255)) for s in line_strs]
        line_gap = 1
        block_h = sum(s.get_height() for s in surfs) + line_gap * max(0, len(surfs) - 1)
        y = rect.y + (rect.h - block_h) // 2
        for i, surf in enumerate(surfs):
            x = rect.x + (rect.w - surf.get_width()) // 2
            self.screen.blit(surf, (x, y))
            y += surf.get_height() + (line_gap if i < len(surfs) - 1 else 0)

    def _font(self, size: int) -> pygame.font.Font:
        try:
            if BUNDLED_FONT_PATH.exists():
                return pygame.font.Font(str(BUNDLED_FONT_PATH), size)
            return pygame.font.Font(None, size)
        except Exception:
            return pygame.font.Font(None, size)

    def _draw_line(
        self,
        font: pygame.font.Font,
        y: int,
        text: str,
        color: Tuple[int, int, int] = (255, 255, 255),
    ) -> None:
        # Tiny shadow improves readability on saturated color backgrounds.
        shadow = (20, 20, 20) if color != (20, 20, 20) else (240, 240, 240)
        shadow_surf = font.render(text, False, shadow)
        self.screen.blit(shadow_surf, (5, y + 1))
        surf = font.render(text, False, color)
        self.screen.blit(surf, (4, y))

    def _draw_centered_line(
        self,
        font: pygame.font.Font,
        y: int,
        text: str,
        color: Tuple[int, int, int] = (255, 255, 255),
        center_width: int = SCREEN_WIDTH,
    ) -> None:
        shadow = (20, 20, 20) if color != (20, 20, 20) else (240, 240, 240)
        surf = font.render(text, False, color)
        shadow_surf = font.render(text, False, shadow)
        x = max(0, (center_width - surf.get_width()) // 2)
        self.screen.blit(shadow_surf, (x + 1, y + 1))
        self.screen.blit(surf, (x, y))


if __name__ == "__main__":
    DartCheckerGame().run()
