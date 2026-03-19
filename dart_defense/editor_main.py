import os
import sys
from typing import Tuple, Optional

import pygame

from editor_state import (
    EditorState,
    ToolName,
    load_level_for_edit,
    save_level,
    CELL_WIDTH,
    CELL_HEIGHT,
    GRID_WIDTH,
    GRID_HEIGHT,
    pixel_to_cell,
    cell_to_pixel,
)

SCALE = 4  # Map is drawn at logical resolution, displayed at 4x
UI_WIDTH = 80 * SCALE  # Extra pixels on the right for panels, not covering the map
BG_COLOR = (5, 5, 15)
PATH_COLOR = (80, 200, 255)
TOWER_COLOR = (0, 200, 120)
TOWER_SELECTED_COLOR = (255, 255, 0)
TEXT_COLOR = (255, 255, 255)
PANEL_BG = (20, 20, 40)


def snap_to_grid(pos: Tuple[int, int]) -> Tuple[int, int]:
    """Snap pixel position to cell coordinates."""
    x, y = pos
    col, row = pixel_to_cell(x, y)
    return cell_to_pixel(col, row)


def load_font(base_dir: str) -> pygame.font.Font:
    # 使用系统 Arial 字体，字体大小直接放大 4 倍，而不是对渲染结果再缩放。
    return pygame.font.SysFont("arial", 24)


class LevelEditor:
    def __init__(self, screen: pygame.Surface, state: EditorState):
        self.screen = screen  # scaled display surface
        self.state = state
        # Logical size is based on level window, not the scaled screen.
        self.width, self.height = state.window_size
        # Off‑screen map surface we draw everything on (logical resolution).
        self.map_surface = pygame.Surface((self.width, self.height))
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.font = load_font(base_dir)
        self.running = True
        self.status: str = ""
        self.dragging_index: Optional[int] = None

    # --- Event handling ---------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYDOWN:
            self._handle_key(event.key, event.mod)
        if event.type == pygame.MOUSEBUTTONDOWN:
            self._handle_mouse_down(event)
        if event.type == pygame.MOUSEBUTTONUP:
            self.dragging_index = None
        if event.type == pygame.MOUSEMOTION:
            self._handle_mouse_move(event)

    def _handle_key(self, key: int, mod: int) -> None:
        # Tool selection
        if key == pygame.K_1:
            self.state.tool = "path"
        elif key == pygame.K_2:
            self.state.tool = "towers"
        elif key == pygame.K_3:
            self.state.tool = "enemy_types"
        elif key == pygame.K_4:
            self.state.tool = "waves"

        # Save / undo / redo
        elif key == pygame.K_s and mod & pygame.KMOD_CTRL:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            save_level(base_dir, self.state)
            self.status = f"saved {self.state.level_name}.json"
        elif key == pygame.K_z and mod & pygame.KMOD_CTRL:
            self.state.undo()
        elif key == pygame.K_y and mod & pygame.KMOD_CTRL:
            self.state.redo()

        # Quick quit
        elif key == pygame.K_ESCAPE:
            self.running = False

        # Enemy types editing (when active)
        if self.state.tool == "enemy_types":
            items = self.state.get_enemy_types()
            if key == pygame.K_UP:
                if items:
                    idx = (self.state.selected_index or 0) - 1
                    self.state.selected_index = max(0, idx)
            elif key == pygame.K_DOWN:
                if items:
                    idx = (self.state.selected_index or 0) + 1
                    self.state.selected_index = min(len(items) - 1, idx)
            elif key == pygame.K_n:
                # Add a new enemy type with a generated name.
                existing_names = {name for name, _ in items}
                i = 1
                while True:
                    candidate = f"type{i}"
                    if candidate not in existing_names:
                        break
                    i += 1
                items.append((candidate, {"speed": 25.0, "max_hp": 5}))
                self.state.set_enemy_types(items)
                self.state.selected_index = len(items) - 1
            elif key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                if items and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    if 0 <= idx < len(items):
                        name, _ = items[idx]
                        # Prevent deleting types that are still referenced by waves.
                        waves = self.state.get_waves()
                        if any(w.get("enemy_type") == name for w in waves):
                            self.status = f"cannot delete '{name}': used in waves"
                        else:
                            del items[idx]
                            self.state.set_enemy_types(items)
                            if items:
                                self.state.selected_index = min(idx, len(items) - 1)
                            else:
                                self.state.selected_index = None
            elif key == pygame.K_q:
                # Decrease speed
                if items and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    name, spec = items[idx]
                    spec = dict(spec)
                    spec["speed"] = max(1.0, float(spec.get("speed", 25.0)) - 5.0)
                    items[idx] = (name, spec)
                    self.state.set_enemy_types(items)
            elif key == pygame.K_w:
                # Increase speed
                if items and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    name, spec = items[idx]
                    spec = dict(spec)
                    spec["speed"] = float(spec.get("speed", 25.0)) + 5.0
                    items[idx] = (name, spec)
                    self.state.set_enemy_types(items)
            elif key == pygame.K_a:
                # Decrease max_hp
                if items and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    name, spec = items[idx]
                    spec = dict(spec)
                    hp = int(spec.get("max_hp", 5)) - 1
                    spec["max_hp"] = max(1, hp)
                    items[idx] = (name, spec)
                    self.state.set_enemy_types(items)
            elif key == pygame.K_s:
                # Increase max_hp
                if items and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    name, spec = items[idx]
                    spec = dict(spec)
                    spec["max_hp"] = int(spec.get("max_hp", 5)) + 1
                    items[idx] = (name, spec)
                    self.state.set_enemy_types(items)

        # Waves editing (when active)
        if self.state.tool == "waves":
            waves = self.state.get_waves()
            if key == pygame.K_UP:
                if waves:
                    idx = (self.state.selected_index or 0) - 1
                    self.state.selected_index = max(0, idx)
            elif key == pygame.K_DOWN:
                if waves:
                    idx = (self.state.selected_index or 0) + 1
                    self.state.selected_index = min(len(waves) - 1, idx)
            elif key == pygame.K_n:
                # Add new wave using the first enemy type if available.
                enemy_types = self.state.get_enemy_types()
                enemy_name = enemy_types[0][0] if enemy_types else "basic"
                waves.append(
                    {"enemy_type": enemy_name, "count": 10, "spawn_interval": 1.0}
                )
                self.state.set_waves(waves)
                self.state.selected_index = len(waves) - 1
            elif key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                if waves and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    if 0 <= idx < len(waves):
                        del waves[idx]
                        self.state.set_waves(waves)
                        if waves:
                            self.state.selected_index = min(idx, len(waves) - 1)
                        else:
                            self.state.selected_index = None
            elif key == pygame.K_q:
                # Decrease count
                if waves and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    wave = dict(waves[idx])
                    wave["count"] = max(1, int(wave.get("count", 1)) - 1)
                    waves[idx] = wave
                    self.state.set_waves(waves)
            elif key == pygame.K_w:
                # Increase count
                if waves and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    wave = dict(waves[idx])
                    wave["count"] = int(wave.get("count", 1)) + 1
                    waves[idx] = wave
                    self.state.set_waves(waves)
            elif key == pygame.K_a:
                # Decrease spawn interval
                if waves and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    wave = dict(waves[idx])
                    si = float(wave.get("spawn_interval", 1.0)) - 0.1
                    wave["spawn_interval"] = max(0.1, round(si, 2))
                    waves[idx] = wave
                    self.state.set_waves(waves)
            elif key == pygame.K_s:
                # Increase spawn interval
                if waves and self.state.selected_index is not None:
                    idx = self.state.selected_index
                    wave = dict(waves[idx])
                    si = float(wave.get("spawn_interval", 1.0)) + 0.1
                    wave["spawn_interval"] = round(si, 2)
                    waves[idx] = wave
                    self.state.set_waves(waves)
            elif key in (pygame.K_LEFT, pygame.K_RIGHT):
                # Cycle enemy type
                enemy_types = self.state.get_enemy_types()
                if waves and enemy_types and self.state.selected_index is not None:
                    names = [name for name, _ in enemy_types]
                    idx = self.state.selected_index
                    wave = dict(waves[idx])
                    cur_name = wave.get("enemy_type", names[0])
                    if cur_name in names:
                        i = names.index(cur_name)
                    else:
                        i = 0
                    if key == pygame.K_LEFT:
                        i = (i - 1) % len(names)
                    else:
                        i = (i + 1) % len(names)
                    wave["enemy_type"] = names[i]
                    waves[idx] = wave
                    self.state.set_waves(waves)

    def _nearest_index(self, mouse_pos, points, radius: float = 6.0) -> Optional[int]:
        mx, my = mouse_pos
        best_idx = None
        best_d2 = radius * radius
        for i, (x, y) in enumerate(points):
            dx = x - mx
            dy = y - my
            d2 = dx * dx + dy * dy
            if d2 <= best_d2:
                best_d2 = d2
                best_idx = i
        return best_idx

    def _handle_mouse_down(self, event: pygame.event.Event) -> None:
        # Map from scaled screen space back to logical canvas space.
        lx = event.pos[0] / SCALE
        ly = event.pos[1] / SCALE
        pos = snap_to_grid((lx, ly))

        if self.state.tool == "path":
            pts = self.state.path
            if event.button == 1:
                # Left click: add or start dragging nearest point.
                idx = self._nearest_index(pos, pts)
                if idx is not None:
                    self.dragging_index = idx
                    self.state.selected_index = idx
                else:
                    pts.append(pos)
                    self.state.path = pts
            elif event.button == 3:
                # Right click: delete nearest point.
                idx = self._nearest_index(pos, pts)
                if idx is not None:
                    del pts[idx]
                    self.state.path = pts

        elif self.state.tool == "towers":
            spawns = self.state.tower_spawns
            # Convert tower cell coordinates to pixel centers for nearest_index
            centers = [
                cell_to_pixel(int(s.get("col", 0)), int(s.get("row", 0))) for s in spawns
            ]
            if event.button == 1:
                idx = self._nearest_index(pos, centers)
                if idx is not None:
                    self.dragging_index = idx
                    self.state.selected_index = idx
                else:
                    col, row = pixel_to_cell(pos[0], pos[1])
                    spawns.append(
                        {"col": col, "row": row, "range": 40.0, "fire_rate": 1.0, "damage": 1.0}
                    )
                    self.state.tower_spawns = spawns
            elif event.button == 3:
                idx = self._nearest_index(pos, centers)
                if idx is not None:
                    del spawns[idx]
                    self.state.tower_spawns = spawns

    def _handle_mouse_move(self, event: pygame.event.Event) -> None:
        lx = event.pos[0] / SCALE
        ly = event.pos[1] / SCALE
        pos = snap_to_grid((lx, ly))
        if self.state.tool == "path":
            pts = self.state.path
            if self.dragging_index is not None and 0 <= self.dragging_index < len(pts):
                pts[self.dragging_index] = pos
                self.state.path = pts
        elif self.state.tool == "towers":
            spawns = self.state.tower_spawns
            if self.dragging_index is not None and 0 <= self.dragging_index < len(
                spawns
            ):
                col, row = pixel_to_cell(pos[0], pos[1])
                spawns[self.dragging_index]["col"] = col
                spawns[self.dragging_index]["row"] = row
                self.state.tower_spawns = spawns

    # --- Rendering --------------------------------------------------------------

    def _render_text_big(
        self, text: str, color: Tuple[int, int, int]
    ) -> pygame.Surface:
        """Render text using a large font size (no extra scaling)."""
        return self.font.render(text, False, color)

    def draw(self) -> None:
        # --- draw map (logical space, then scale) ---
        self.map_surface.fill(BG_COLOR)
        self._draw_grid()
        self._draw_path()
        self._draw_towers()
        # Scale map to the left portion of the screen.
        map_scaled = pygame.transform.scale(
            self.map_surface, (self.width * SCALE, self.height * SCALE)
        )
        self.screen.blit(map_scaled, (0, 0))

        # --- draw labels and UI directly in screen space (not scaled) ---
        self._draw_path_labels_screen()
        self._draw_enemy_types_panel()
        self._draw_waves_panel()
        self._draw_status_bar()

    def _draw_grid(self) -> None:
        # Draw vertical lines (cell boundaries)
        for col in range(GRID_WIDTH + 1):
            x = col * CELL_WIDTH
            pygame.draw.line(self.map_surface, (15, 15, 30), (x, 0), (x, self.height))
        # Draw horizontal lines (cell boundaries)
        for row in range(GRID_HEIGHT + 1):
            y = row * CELL_HEIGHT
            pygame.draw.line(self.map_surface, (15, 15, 30), (0, y), (self.width, y))

    def _draw_path(self) -> None:
        pts = self.state.path
        if len(pts) > 1:
            pygame.draw.lines(self.map_surface, PATH_COLOR, False, pts, 2)
        for i, (x, y) in enumerate(pts):
            pygame.draw.circle(self.map_surface, PATH_COLOR, (int(x), int(y)), 3)

    def _draw_path_labels_screen(self) -> None:
        """Draw path point indices with cell coordinates directly to the scaled screen."""
        cell_path = self.state.level.get("path", [])
        pts = self.state.path  # Pixel coordinates for rendering
        for i, (x, y) in enumerate(pts):
            if i < len(cell_path):
                col, row = cell_path[i]
                label_text = f"{i}({col},{row})"
            else:
                label_text = str(i)
            sx = int(x * SCALE)
            sy = int(y * SCALE)
            label = self._render_text_big(label_text, TEXT_COLOR)
            rect = label.get_rect()
            # Place label slightly above and to the right of the map point.
            rect.center = (sx + rect.width // 2, sy - rect.height // 2 - 4)
            self.screen.blit(label, rect)

    def _draw_towers(self) -> None:
        spawns = self.state.tower_spawns
        for idx, spec in enumerate(spawns):
            col = int(spec.get("col", 0))
            row = int(spec.get("row", 0))
            x, y = cell_to_pixel(col, row)
            color = (
                TOWER_SELECTED_COLOR
                if idx == (self.state.selected_index or -1)
                else TOWER_COLOR
            )
            pygame.draw.circle(self.map_surface, color, (int(x), int(y)), 4, 1)

    def _draw_enemy_types_panel(self) -> None:
        items = self.state.get_enemy_types()
        if not items:
            return
        screen_w, _ = self.screen.get_size()
        map_w = self.width * SCALE
        # Panel occupies the upper half of the UI strip on the right.
        w = max(screen_w - map_w, UI_WIDTH)
        max_h = (self.height // 2) * SCALE
        rect = pygame.Rect(map_w, 0, w, max_h)
        pygame.draw.rect(self.screen, PANEL_BG, rect)

        # Title
        title = self._render_text_big("enemy types", TEXT_COLOR)
        title_rect = title.get_rect()
        title_rect.topleft = (map_w + 6, 6)
        self.screen.blit(title, title_rect)

        # List entries
        y = title_rect.bottom + 8
        for index, (name, spec) in enumerate(items):
            speed = spec.get("speed", 0)
            hp = spec.get("max_hp", 0)
            text = f"{name} v{speed:.0f} hp{hp}"
            color = (
                TOWER_SELECTED_COLOR
                if self.state.tool == "enemy_types"
                and self.state.selected_index is not None
                and index == self.state.selected_index
                else TEXT_COLOR
            )
            label = self._render_text_big(text, color)
            label_rect = label.get_rect()
            label_rect.topleft = (map_w + 6, y)
            self.screen.blit(label, label_rect)
            y += label_rect.height + 4

    def _draw_waves_panel(self) -> None:
        waves = self.state.get_waves()
        if not waves:
            return
        screen_w, screen_h = self.screen.get_size()
        map_w = self.width * SCALE
        w = max(screen_w - map_w, UI_WIDTH)
        h = (self.height // 2) * SCALE
        rect_top = screen_h - h - 12
        rect = pygame.Rect(map_w, rect_top, w, h)
        pygame.draw.rect(self.screen, PANEL_BG, rect)

        # Title
        title = self._render_text_big("waves", TEXT_COLOR)
        title_rect = title.get_rect()
        title_rect.topleft = (map_w + 6, rect_top + 6)
        self.screen.blit(title, title_rect)

        # List entries
        y = title_rect.bottom + 8
        for i, wave in enumerate(waves):
            etype = wave.get("enemy_type", "?")
            count = int(wave.get("count", 0))
            si = float(wave.get("spawn_interval", 0.0))
            text = f"{i}: {etype} x{count} t{si:.1f}"
            color = (
                TOWER_SELECTED_COLOR
                if self.state.tool == "waves" and self.state.selected_index == i
                else TEXT_COLOR
            )
            label = self._render_text_big(text, color)
            label_rect = label.get_rect()
            label_rect.topleft = (map_w + 6, y)
            self.screen.blit(label, label_rect)
            y += label_rect.height + 4

    def _draw_status_bar(self) -> None:
        # Bottom status bar drawn directly on screen (unscaled text).
        screen_w, screen_h = self.screen.get_size()
        bar_h = 12 * SCALE
        rect = pygame.Rect(0, screen_h - bar_h, screen_w, bar_h)
        pygame.draw.rect(self.screen, PANEL_BG, rect)

        tool_name = self.state.tool
        star = "*" if self.state.modified else ""
        text = f"{star}{self.state.level_name}.json  tool:[1-path 2-towers 3-enemy 4-waves] current:{tool_name}"
        if self.status:
            text += f" | {self.status}"
        label = self._render_text_big(text, TEXT_COLOR)
        label_rect = label.get_rect()
        # Vertically居中在状态栏里，稍微向左留一点内边距。
        label_rect.topleft = (6, screen_h - bar_h + (bar_h - label_rect.height) // 2)
        self.screen.blit(label, label_rect)


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))

    pygame.init()
    pygame.font.init()

    level_name = "level1"
    if len(sys.argv) > 1:
        level_name = sys.argv[1]

    state = load_level_for_edit(base_dir, level_name)
    w, h = state.window_size
    # Physical window is map area (scaled by 4) plus a fixed-width UI strip.
    screen_width = w * SCALE + UI_WIDTH
    screen_height = h * SCALE
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption(f"Dart Defense Level Editor - {level_name}")

    editor = LevelEditor(screen, state)
    clock = pygame.time.Clock()
    FPS = 60

    while editor.running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            editor.handle_event(event)
        editor.draw()
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
