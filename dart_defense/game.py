import math
import os
import random
import pygame

from enemy import Enemy, EnemyType
from level_flow import playfield_transition_blocked, should_level_clear
from level_loader import list_level_names, load_level
from tower import Tower
from bullet import Bullet
from hit_effect import HitEffect
from upgrades import UpgradeMilestone, UpgradeTrack
from asset_manager import AssetManager
from dart_element import element_key_for_dart_index
from dart_hit_effect import DartHitEffect

# Grid constants
CELL_WIDTH = 32
CELL_HEIGHT = 16
GRID_WIDTH = 4
GRID_HEIGHT = 8
GAME_AREA_HEIGHT = 128  # Top 128 pixels for game, bottom 32 for UI
# Below this width, HUD uses two tight columns and short labels (e.g. 64px-wide devices).
HUD_NARROW_MAX_WIDTH = 80


def cell_to_pixel(col: int, row: int) -> tuple[float, float]:
    """Convert cell coordinates to pixel coordinates.
    
    Args:
        col: Column index (0 to GRID_WIDTH-1)
        row: Row index (0 to GRID_HEIGHT-1)
        
    Returns:
        (pixel_x, pixel_y) tuple
    """
    pixel_x = col * CELL_WIDTH + CELL_WIDTH // 2
    pixel_y = row * CELL_HEIGHT + CELL_HEIGHT // 2
    return float(pixel_x), float(pixel_y)


def pixel_to_cell(pixel_x: float, pixel_y: float) -> tuple[int, int]:
    """Convert pixel coordinates to cell coordinates.
    
    Args:
        pixel_x: Pixel x coordinate
        pixel_y: Pixel y coordinate
        
    Returns:
        (col, row) tuple
    """
    col = int(pixel_x // CELL_WIDTH)
    row = int(pixel_y // CELL_HEIGHT)
    return col, row


def is_valid_cell(col: int, row: int) -> bool:
    """Check if cell coordinates are within grid bounds.
    
    Args:
        col: Column index
        row: Row index
        
    Returns:
        True if valid, False otherwise
    """
    return 0 <= col < GRID_WIDTH and 0 <= row < GRID_HEIGHT


class GameState:
    MENU = "menu"
    PLAY = "play"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    LEVEL_CLEAR = "level_clear"
    GAME_COMPLETE = "game_complete"


class DartDefenseGame:
    """Core Dart Defense game loop and state container."""

    TOWER_SPAWN_DURATION = 0.45
    # pygame font.render(…, antialias, …): False keeps edges hard at low resolution.
    UI_FONT_ANTIALIAS = False
    # Point size for Source Code Pro and system fallback; PICO-8 uses its own fixed grid.
    UI_FONT_SIZE = 10
    MENU_PROMPT_TEXT = "Foes incoming"
    # One full brightness cycle on the title prompt (seconds).
    MENU_PROMPT_BREATH_PERIOD_S = 2.4
    # Enemy destroy sprite: 5 frames at 8 fps (must match removal loop).
    ENEMY_DESTROY_ANIM_FPS = 8
    ENEMY_DESTROY_FRAME_COUNT = 5
    DESTROY_ANIM_DURATION = ENEMY_DESTROY_FRAME_COUNT / float(ENEMY_DESTROY_ANIM_FPS)

    def __init__(self, screen, config):
        self.screen = screen
        self.config = config
        self.state = GameState.MENU
        self.width, self.height = screen.get_size()

        # Timing
        self.time = 0.0

        # Initialize asset manager
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.asset_manager = AssetManager(base_dir)
        self.menu_background = self.asset_manager.get_image("title_background")
        
        # Cache enemy sprite frames for fast lookup during rendering
        # Format: {(sprite_id, anim_type): [frames]}
        self.enemy_sprite_cache = {}
        for sprite_id in range(1, 13):  # Sprites 1-12
            for anim_type in ("walking", "destroy"):
                frames = self.asset_manager.get_enemy_sprite_frames(sprite_id, anim_type)
                if frames:
                    self.enemy_sprite_cache[(sprite_id, anim_type)] = frames
        self.tower_sprite_cache = {}
        for tower_type in ("archer", "frost", "cannon", "lightning"):
            for tower_level in (1, 2):
                for anim_type in ("idle", "attack"):
                    frames = self.asset_manager.get_tower_frames(tower_type, tower_level, anim_type)
                    if frames:
                        self.tower_sprite_cache[(tower_type, tower_level, anim_type)] = frames
        self.bullet_sprite_cache = {}
        for tower_type in ("archer", "frost", "cannon", "lightning"):
            for tower_level in (1, 2):
                for anim_type in ("fly", "hit"):
                    frames = self.asset_manager.get_bullet_frames(tower_type, tower_level, anim_type)
                    if frames:
                        self.bullet_sprite_cache[(tower_type, tower_level, anim_type)] = frames

        self.dart_hit_frames = self.asset_manager.load_dart_hit_effect_frames()

        # UI font: Source Code Pro Light (bundled), else PICO-8, else system default.
        scp_path = os.path.join(base_dir, "assets", "fonts", "SourceCodePro-Light.ttf")
        pico8_path = os.path.join(base_dir, "..", "minigolf", "PICO-8.ttf")
        if os.path.exists(scp_path):
            self.font = pygame.font.Font(scp_path, self.UI_FONT_SIZE)
        elif os.path.exists(pico8_path):
            self.font = pygame.font.Font(pico8_path, 6)
        else:
            self.font = pygame.font.SysFont(None, self.UI_FONT_SIZE)

        self.level_ids = list_level_names()
        if not self.level_ids:
            raise RuntimeError("No level JSON files found in dart_defense/levels/")
        self._start_level(self.level_ids[0])

    def _start_level(self, level_id: str) -> None:
        """Load a level by id (JSON stem) and reset run-scoped simulation state."""
        level = load_level(level_id)
        self.current_level_id = level_id
        self.time = 0.0

        self.path_cells = []
        for col, row in level["path"]:
            col = max(0, min(GRID_WIDTH - 1, int(col)))
            row = max(0, min(GRID_HEIGHT - 1, int(row)))
            self.path_cells.append((col, row))
        self.path = [cell_to_pixel(col, row) for col, row in self.path_cells]

        self.enemy_types = {
            name: EnemyType(name=name, speed=spec["speed"], max_hp=spec["max_hp"])
            for name, spec in level["enemy_types"].items()
        }

        self.waves = level["waves"]
        self.current_wave_index = 0
        self.spawn_timer = 0.0
        self.spawned_in_wave = 0

        self.towers = [
            Tower(
                pos=cell_to_pixel(int(spec["col"]), int(spec["row"])),
                range=float(spec["range"]),
                fire_rate=float(spec["fire_rate"]),
                damage=float(spec["damage"]),
                tower_type=str(spec.get("tower_type", "archer")),
                tower_level=int(spec.get("tower_level", 1)),
                active=False,
            )
            for spec in level["tower_spawns"]
        ]
        if self.towers:
            self.towers[0].active = True

        milestones: list[UpgradeMilestone] = []
        for raw in level["upgrade_milestones"]:
            params = dict(raw)
            kill_points = int(params.pop("kill_points"))
            kind = params.pop("type")
            milestones.append(
                UpgradeMilestone(kill_points=kill_points, kind=kind, params=params)
            )
        self.upgrades = UpgradeTrack(milestones)

        self.enemies = []
        self.bullets = []
        self.hit_effects = []
        self.dart_hit_effects: list[DartHitEffect] = []
        self.lives = int(level.get("lives", 10))
        self.kill_count = 0
        self.dart_hits_count = 0
        self.pending_dart_pause = False
        self.start_anim_start_time = -1.0
        self.end_anim_start_time = -1.0
        self.prev_enemy_count = 0
        self.tilemap, self.start_pos, self.end_pos = self._build_tilemap()

    def _next_level_id(self) -> str | None:
        try:
            i = self.level_ids.index(self.current_level_id)
        except ValueError:
            return None
        if i + 1 < len(self.level_ids):
            return self.level_ids[i + 1]
        return None

    def _campaign_level_index_1based(self) -> int:
        return self.level_ids.index(self.current_level_id) + 1

    def update(self, dt, dart_hits, button_releases):
        """Advance game simulation by dt seconds."""
        self.time += dt

        if self.state == GameState.MENU:
            self._update_menu(button_releases)
        elif self.state == GameState.PLAY:
            self._update_play(dt, dart_hits, button_releases)
        elif self.state == GameState.PAUSED:
            self._update_paused(button_releases)
        elif self.state == GameState.GAME_OVER:
            self._update_game_over(button_releases)
        elif self.state == GameState.LEVEL_CLEAR:
            self._update_level_clear(button_releases)
        elif self.state == GameState.GAME_COMPLETE:
            self._update_game_complete(button_releases)

    def render(self):
        """Render current game state using simple colored shapes."""
        if self.state == GameState.MENU:
            self._render_menu()
        elif self.state == GameState.PLAY:
            self._render_play()
        elif self.state == GameState.PAUSED:
            self._render_paused()
        elif self.state == GameState.GAME_OVER:
            self._render_game_over()
        elif self.state == GameState.LEVEL_CLEAR:
            self._render_level_clear()
        elif self.state == GameState.GAME_COMPLETE:
            self._render_game_complete()

    # --- Internal state handlers -------------------------------------------------

    def _update_menu(self, button_releases):
        if any(button_releases.values()):
            self._start_level(self.level_ids[0])
            self.state = GameState.PLAY

    def _update_play(self, dt, dart_hits, button_releases):
        self.dart_hit_effects = [d for d in self.dart_hit_effects if not d.prune]

        # Advance waves and spawn enemies
        self._update_spawning(dt)
        
        # Check for enemy spawns (trigger start animation)
        current_enemy_count = len(self.enemies)
        if current_enemy_count > self.prev_enemy_count:
            # Enemy spawned - trigger start animation
            self.start_anim_start_time = self.time
        self.prev_enemy_count = current_enemy_count

        # Update enemies
        for enemy in self.enemies:
            was_at_end = enemy.reached_end
            enemy.update(dt)
            if enemy.reached_end and not was_at_end and not enemy.dead:
                # Enemy just reached end - trigger end animation
                self.end_anim_start_time = self.time
                self.lives -= 1
                enemy.dead = True
            elif enemy.reached_end and not enemy.dead:
                # Enemy already at end, just mark as dead
                self.lives -= 1
                enemy.dead = True
        if self.lives <= 0:
            self.state = GameState.GAME_OVER
            return

        # Update towers and spawn bullets
        for tower in self.towers:
            new_bullets = tower.update(dt, self.enemies)
            self.bullets.extend(new_bullets)
        
        # Check for enemies that died from tower damage and set destroy animation time
        for enemy in self.enemies:
            if enemy.dead and enemy.destroy_anim_start_time < 0:
                enemy.destroy_anim_start_time = self.time

        # Update bullets (visual only)
        for bullet in self.bullets:
            bullet.update(dt)
            if bullet.just_expired and bullet.impact_pos is not None:
                self.hit_effects.append(
                    HitEffect(
                        pos=bullet.impact_pos,
                        tower_type=bullet.tower_type,
                        tower_level=bullet.tower_level,
                    )
                )
        
        # Check for enemies that died from bullet damage and set destroy animation time
        for enemy in self.enemies:
            if enemy.dead and enemy.destroy_anim_start_time < 0:
                enemy.destroy_anim_start_time = self.time

        # Remove dead bullets
        self.bullets = [b for b in self.bullets if b.alive]
        for effect in self.hit_effects:
            effect.update(dt)
        self.hit_effects = [e for e in self.hit_effects if e.alive]
        
        # Remove dead enemies only after destroy animation completes
        ddur = self.DESTROY_ANIM_DURATION
        alive_enemies = []
        for enemy in self.enemies:
            if enemy.reached_end:
                # Remove enemies that reached the end immediately
                continue
            if enemy.dead:
                if enemy.destroy_anim_start_time < 0.0:
                    enemy.destroy_anim_start_time = self.time
                elapsed = self.time - enemy.destroy_anim_start_time
                if elapsed >= ddur:
                    continue
            alive_enemies.append(enemy)
        self.enemies = alive_enemies

        # Dart hits: damage at mid-animation when element strips exist; else immediate.
        self._apply_dart_hits(dart_hits)
        for dfx in self.dart_hit_effects:
            dfx.update(dt)
            mid_t = dfx._duration * 0.5
            if not dfx.damage_applied and dfx.elapsed >= mid_t:
                self._apply_dart_aoe_damage(dfx.anchor, dfx.radius, dfx.damage)
                dfx.damage_applied = True
            if dfx.elapsed >= dfx._duration:
                dfx.prune = True
        for enemy in self.enemies:
            if enemy.dead and enemy.destroy_anim_start_time < 0:
                enemy.destroy_anim_start_time = self.time

        # Count any new kills from towers or dart splash
        self._update_kill_counts()

        if not self._playfield_blocks_transition():
            # Level clear wins over 3rd-dart pause when both become eligible together.
            if should_level_clear(self.current_wave_index, len(self.waves), len(self.enemies)):
                self.pending_dart_pause = False
                self.state = GameState.LEVEL_CLEAR
            elif self.pending_dart_pause:
                self.state = GameState.PAUSED
                self.pending_dart_pause = False

    def _playfield_blocks_transition(self) -> bool:
        return playfield_transition_blocked(
            len(self.dart_hit_effects),
            self.time,
            self.DESTROY_ANIM_DURATION,
            self.enemies,
        )

    def _update_game_over(self, button_releases):
        if any(button_releases.values()):
            self._start_level(self.current_level_id)
            self.state = GameState.PLAY

    def _update_level_clear(self, button_releases):
        if any(button_releases.values()):
            nxt = self._next_level_id()
            if nxt is not None:
                self._start_level(nxt)
                self.state = GameState.PLAY
            else:
                self.state = GameState.GAME_COMPLETE

    def _update_game_complete(self, button_releases):
        if any(button_releases.values()):
            self.state = GameState.MENU

    def _update_paused(self, button_releases):
        # Any button resumes play from the paused state.
        if any(button_releases.values()):
            self.state = GameState.PLAY

    # --- Tilemap helpers ---------------------------------------------------------

    def _build_tilemap(self):
        """Build tilemap from path, auto-generating road tiles.

        Returns:
            tuple: (tilemap, start_pos, end_pos) where:
                - tilemap: 2D list tilemap[row][col] = tile_name
                - start_pos: (col, row) tuple for start position, or None
                - end_pos: (col, row) tuple for end position, or None
        """
        # Initialize with grass
        tilemap = [["grass" for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]

        if not self.path_cells:
            return tilemap, None, None

        # First pass: fill straight segments (horizontal/vertical) between path cells.
        for i in range(len(self.path_cells) - 1):
            col1, row1 = self.path_cells[i]
            col2, row2 = self.path_cells[i + 1]

            if col1 == col2:
                # Vertical segment
                step = 1 if row2 >= row1 else -1
                for r in range(row1, row2 + step, step):
                    if is_valid_cell(col1, r) and tilemap[r][col1] == "grass":
                        tilemap[r][col1] = "road-v"
            elif row1 == row2:
                # Horizontal segment
                step = 1 if col2 >= col1 else -1
                for c in range(col1, col2 + step, step):
                    if is_valid_cell(c, row1) and tilemap[row1][c] == "grass":
                        tilemap[row1][c] = "road-h"

        # Helper to map direction vector to a cardinal character.
        def _dir_to_card(dx, dy):
            """Map a delta between cells to one of R/L/U/D.

            We only care about the sign (direction), not the exact distance,
            so segments that span multiple cells still get a valid direction.
            """
            if dx > 0 and dy == 0:
                return "R"
            if dx < 0 and dy == 0:
                return "L"
            if dy > 0 and dx == 0:
                return "D"
            if dy < 0 and dx == 0:
                return "U"
            return None

        # Second pass: assign corner tiles at turn cells.
        n = len(self.path_cells)
        for i in range(1, n - 1):
            col, row = self.path_cells[i]
            prev_col, prev_row = self.path_cells[i - 1]
            next_col, next_row = self.path_cells[i + 1]

            # Direction we came FROM (reverse of movement direction)
            dx_in = prev_col - col
            dy_in = prev_row - row
            # Direction we're going TO
            dx_out = next_col - col
            dy_out = next_row - row

            dir_in = _dir_to_card(dx_in, dy_in)
            dir_out = _dir_to_card(dx_out, dy_out)

            # If either direction is None or both are the same axis, it's straight.
            if not dir_in or not dir_out or dir_in == dir_out:
                # Keep whatever straight road was assigned in the first pass.
                continue

            # Map direction pairs to corner sprites.
            # - Left to down (L->D) -> road-dl
            # - Left to up (L->U) -> road-tl
            # - Right to down (R->D) -> road-dr
            # - Right to up (R->U) -> road-tr
            if dir_in == "L" and dir_out == "D":
                # Left to down -> road-dl
                corner = "road-dl"
            elif dir_in == "D" and dir_out == "L":
                # Down to left -> road-dl (same corner, reverse direction)
                corner = "road-dl"
            elif dir_in == "R" and dir_out == "D":
                # Right to down -> road-dr
                corner = "road-dr"
            elif dir_in == "D" and dir_out == "R":
                # Down to right -> road-dr (same corner, reverse direction)
                corner = "road-dr"
            elif dir_in == "L" and dir_out == "U":
                # Left to up -> road-tl
                corner = "road-tl"
            elif dir_in == "U" and dir_out == "L":
                # Up to left -> road-tl (same corner, reverse direction)
                corner = "road-tl"
            elif dir_in == "R" and dir_out == "U":
                # Right to up -> road-tr
                corner = "road-tr"
            elif dir_in == "U" and dir_out == "R":
                # Up to right -> road-tr (same corner, reverse direction)
                corner = "road-tr"
            else:
                # Fallback: leave straight tile in place.
                continue

            if is_valid_cell(col, row):
                tilemap[row][col] = corner

        # Store start and end positions (don't override road tiles)
        # Positions are already clamped to valid bounds
        start_pos = None
        end_pos = None
        if self.path_cells:
            start_col, start_row = self.path_cells[0]
            if is_valid_cell(start_col, start_row):
                start_pos = (start_col, start_row)

        if len(self.path_cells) > 1:
            end_col, end_row = self.path_cells[-1]
            if is_valid_cell(end_col, end_row):
                end_pos = (end_col, end_row)

        return tilemap, start_pos, end_pos

    # --- Rendering helpers -------------------------------------------------------

    def _render_tilemap(self, surface):
        """Render the tilemap background to the given surface.
        
        Args:
            surface: pygame.Surface to render tiles to
        """
        # First pass: render all road and grass tiles
        for row in range(GRID_HEIGHT):
            for col in range(GRID_WIDTH):
                tile_name = self.tilemap[row][col]
                pixel_x = col * CELL_WIDTH
                pixel_y = row * CELL_HEIGHT
                
                # Regular tile
                tile_img = self.asset_manager.get_image(tile_name)
                if tile_img:
                    surface.blit(tile_img, (pixel_x, pixel_y))
                else:
                    # Fallback: draw a colored rectangle
                    color = (0, 100, 0) if tile_name == "grass" else (60, 60, 60)
                    pygame.draw.rect(
                        surface, color, (pixel_x, pixel_y, CELL_WIDTH, CELL_HEIGHT)
                    )
        
        # Animation parameters
        ANIMATION_FPS = 8  # Frames per second for sprite animations
        
        # Second pass: overlay start sprite centered on start cell
        if self.start_pos:
            start_col, start_row = self.start_pos
            pixel_x = start_col * CELL_WIDTH
            pixel_y = start_row * CELL_HEIGHT
            frames = self.asset_manager.get_spritesheet_frames("start")
            if frames:
                if self.start_anim_start_time >= 0:
                    # Animation is playing
                    elapsed = self.time - self.start_anim_start_time
                    frame_index = int(elapsed * ANIMATION_FPS)
                    if frame_index >= len(frames):
                        # Animation finished, stop playing
                        self.start_anim_start_time = -1.0
                        frame_index = len(frames) - 1  # Show last frame
                    sprite = frames[frame_index]
                else:
                    # No animation, show first frame
                    sprite = frames[0]
                # Center the sprite on the tile
                sprite_x = pixel_x + (CELL_WIDTH - sprite.get_width()) // 2
                sprite_y = pixel_y + (CELL_HEIGHT - sprite.get_height()) // 2
                surface.blit(sprite, (sprite_x, sprite_y))
        
        # Third pass: overlay end sprite centered on end cell
        if self.end_pos:
            end_col, end_row = self.end_pos
            pixel_x = end_col * CELL_WIDTH
            pixel_y = end_row * CELL_HEIGHT
            frames = self.asset_manager.get_spritesheet_frames("end")
            if frames:
                if self.end_anim_start_time >= 0:
                    # Animation is playing
                    elapsed = self.time - self.end_anim_start_time
                    frame_index = int(elapsed * ANIMATION_FPS)
                    if frame_index >= len(frames):
                        # Animation finished, stop playing
                        self.end_anim_start_time = -1.0
                        frame_index = len(frames) - 1  # Show last frame
                    sprite = frames[frame_index]
                else:
                    # No animation, show first frame
                    sprite = frames[0]
                # Center the sprite on the tile
                sprite_x = pixel_x + (CELL_WIDTH - sprite.get_width()) // 2
                sprite_y = pixel_y + (CELL_HEIGHT - sprite.get_height()) // 2
                surface.blit(sprite, (sprite_x, sprite_y))

    def _draw_status_hud(
        self,
        *,
        wave_total: int,
        wave_disp: int,
        level_1based: int,
        level_total: int,
    ) -> None:
        """Two-row status strip under the playfield; layout adapts to ``self.width``."""
        margin = 2
        w = self.width
        y0 = GAME_AREA_HEIGHT + 1
        narrow = w <= HUD_NARROW_MAX_WIDTH
        if narrow:
            # C = campaign level (avoids clashing with L: lives).
            left_top, right_top = f"L:{self.lives}", f"K:{self.kill_count}"
            left_bot, right_bot = f"C:{level_1based}/{level_total}", f"W:{wave_disp}/{wave_total}"
        else:
            left_top, right_top = f"Lives:{self.lives}", f"Kills:{self.kill_count}"
            left_bot, right_bot = f"Lv{level_1based}/{level_total}", f"W:{wave_disp}/{wave_total}"

        row0_l = self.font.render(left_top, self.UI_FONT_ANTIALIAS, (255, 255, 255))
        row0_r = self.font.render(right_top, self.UI_FONT_ANTIALIAS, (255, 255, 255))
        row1_l = self.font.render(left_bot, self.UI_FONT_ANTIALIAS, (255, 255, 255))
        row1_r = self.font.render(right_bot, self.UI_FONT_ANTIALIAS, (255, 255, 255))
        h0 = max(row0_l.get_height(), row0_r.get_height())
        h1 = max(row1_l.get_height(), row1_r.get_height())
        self.screen.blit(row0_l, (margin, y0))
        self.screen.blit(row0_r, (w - margin - row0_r.get_width(), y0))
        y1 = y0 + h0 + 1
        self.screen.blit(row1_l, (margin, y1))
        self.screen.blit(row1_r, (w - margin - row1_r.get_width(), y1))

    def _blit_shadowed_center(self, y: int, text: str, fg: tuple[int, int, int] = (255, 240, 140)) -> None:
        cx = self.width // 2
        shadow = self.font.render(text, self.UI_FONT_ANTIALIAS, (0, 0, 0))
        surf = self.font.render(text, self.UI_FONT_ANTIALIAS, fg)
        w, _h = surf.get_size()
        x = cx - w // 2
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
            self.screen.blit(shadow, (x + ox, y + oy))
        self.screen.blit(surf, (x, y))

    def _render_paused(self) -> None:
        self._render_play()
        overlay = pygame.Surface((128, GAME_AREA_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))
        self._blit_shadowed_center(48, "Paused", (255, 255, 255))
        self._blit_shadowed_center(62, "Button: Resume", (200, 200, 220))

    def _render_level_clear(self) -> None:
        self.screen.fill((8, 40, 20))
        self._blit_shadowed_center(48, "Level clear", (180, 255, 160))
        nxt = self._next_level_id()
        if nxt is not None:
            self._blit_shadowed_center(64, f"Next: {nxt}", (160, 220, 150))
        else:
            self._blit_shadowed_center(64, "Final level!", (255, 230, 120))
        self._blit_shadowed_center(GAME_AREA_HEIGHT - 14, "Button: Continue", (220, 220, 200))

    def _render_game_complete(self) -> None:
        self.screen.fill((15, 10, 40))
        self._blit_shadowed_center(50, "All clear!", (255, 230, 140))
        self._blit_shadowed_center(66, "Campaign beaten", (200, 180, 255))
        self._blit_shadowed_center(GAME_AREA_HEIGHT - 14, "Button: Title", (200, 200, 220))

    def _render_menu(self):
        if self.menu_background:
            self.screen.blit(self.menu_background, (0, 0))
        else:
            self.screen.fill((10, 10, 30))
        prompt = self.MENU_PROMPT_TEXT
        omega = math.tau / max(self.MENU_PROMPT_BREATH_PERIOD_S, 0.01)
        breath = 0.5 + 0.5 * math.sin(self.time * omega)
        # Warm amber pulse (dim → bright).
        fr = int(205 + 50 * breath)
        fg = int(165 + 75 * breath)
        fb = int(55 + 85 * breath)
        text = self.font.render(prompt, self.UI_FONT_ANTIALIAS, (fr, fg, fb))
        shadow = self.font.render(prompt, self.UI_FONT_ANTIALIAS, (0, 0, 0))
        shadow_alpha = int(100 + 100 * breath)
        shadow.set_alpha(shadow_alpha)
        text_x = (self.width - text.get_width()) // 2
        # Keep menu prompt inside the main 128px play area.
        text_y = GAME_AREA_HEIGHT - text.get_height() - 10
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
            self.screen.blit(shadow, (text_x + ox, text_y + oy))
        self.screen.blit(text, (text_x, text_y))

    def _render_play(self):
        # Clear screen
        self.screen.fill((0, 0, 0))
        
        # Render tilemap (only in top 128x128 game area)
        game_surface = pygame.Surface((128, GAME_AREA_HEIGHT))
        game_surface.fill((0, 0, 0))
        
        # Render tilemap to game surface
        self._render_tilemap(game_surface)
        
        # Blit game surface to screen
        self.screen.blit(game_surface, (0, 0))

        ANIMATION_FPS = 8

        # Draw enemies first so towers (and projectiles) layer on top.
        for enemy in self.enemies:
            ex, ey = int(enemy.pos[0]), int(enemy.pos[1])

            anim_type = "destroy" if enemy.dead else "walking"
            frames = self.enemy_sprite_cache.get((enemy.sprite_id, anim_type))

            if not frames:
                pygame.draw.circle(self.screen, (255, 60, 60), (ex, ey), 3)
                continue

            if enemy.dead:
                if enemy.destroy_anim_start_time >= 0:
                    elapsed = self.time - enemy.destroy_anim_start_time
                    frame_index = min(int(elapsed * ANIMATION_FPS), len(frames) - 1)
                else:
                    frame_index = len(frames) - 1
            else:
                frame_index = int(self.time * ANIMATION_FPS) % len(frames)

            sprite = frames[frame_index]

            sprite_w, sprite_h = sprite.get_size()
            sprite_x = ex - sprite_w // 2
            sprite_y = ey - sprite_h // 2 - 4
            self.screen.blit(sprite, (sprite_x, sprite_y))

            if not enemy.dead:
                hp_text = self.font.render(
                    str(enemy.hp), self.UI_FONT_ANTIALIAS, (255, 255, 255)
                )
                text_rect = hp_text.get_rect(center=(ex, ey - sprite_h // 2 - 4 - 4))
                self.screen.blit(hp_text, text_rect)

        # Draw towers above foes (only unlocked / active)
        base_img = self.asset_manager.get_image("tower_base")
        for tower in self.towers:
            if not tower.active:
                continue
            x, y = tower.pos
            scale, ring_progress = self._tower_spawn_scale_and_progress(tower)
            if ring_progress is not None:
                self._draw_tower_unlock_rings(x, y, ring_progress)

            if base_img:
                if scale < 0.999:
                    base_w, base_h = base_img.get_size()
                    nw = max(1, int(base_w * scale))
                    nh = max(1, int(base_h * scale))
                    drawn_base = pygame.transform.smoothscale(base_img, (nw, nh))
                else:
                    drawn_base = base_img
                base_w, base_h = drawn_base.get_size()
                base_x = int(x - base_w // 2)
                base_y = int(y - base_h // 2)
                self.screen.blit(drawn_base, (base_x, base_y))

            anim_type = "attack" if tower.attack_anim_timer > 0 else "idle"
            frames = self.tower_sprite_cache.get(
                (tower.tower_type, tower.tower_level, anim_type), []
            )
            if not frames and tower.tower_level > 1:
                frames = self.tower_sprite_cache.get((tower.tower_type, 1, anim_type), [])
            if not frames:
                frames = self.tower_sprite_cache.get((tower.tower_type, tower.tower_level, "idle"), [])
            if not frames and tower.tower_level > 1:
                frames = self.tower_sprite_cache.get((tower.tower_type, 1, "idle"), [])

            if frames:
                if anim_type == "attack":
                    elapsed = max(0.0, 0.25 - tower.attack_anim_timer)
                    frame_index = min(int(elapsed * ANIMATION_FPS), len(frames) - 1)
                else:
                    frame_index = int(self.time * ANIMATION_FPS) % len(frames)
                sprite = frames[frame_index]
                if scale < 0.999:
                    sw0, sh0 = sprite.get_size()
                    nw = max(1, int(sw0 * scale))
                    nh = max(1, int(sh0 * scale))
                    sprite = pygame.transform.smoothscale(sprite, (nw, nh))
                sprite_w, sprite_h = sprite.get_size()
                self.screen.blit(sprite, (int(x - sprite_w // 2), int(y - sprite_h + 5)))
            else:
                r = max(1, int(4 * scale))
                pygame.draw.circle(self.screen, (0, 180, 255), (int(x), int(y)), r)

        # Draw bullets
        for bullet in self.bullets:
            bx, by = bullet.pos
            fly_frames = self._get_bullet_frames(
                bullet.tower_type, bullet.tower_level, "fly"
            )
            if fly_frames:
                frame_index = int(self.time * ANIMATION_FPS) % len(fly_frames)
                sprite = fly_frames[frame_index]
                if self._should_rotate_bullet_fly_sprite(bullet.tower_type):
                    rotation_deg = bullet.heading_deg
                    if bullet.tower_type == "archer":
                        rotation_deg += 45.0
                    sprite = pygame.transform.rotate(sprite, rotation_deg)
                sw0, sh0 = sprite.get_size()
                scaled_w = max(sw0 + 1, int(sw0 * 1.35))
                scaled_h = max(sh0 + 1, int(sh0 * 1.35))
                if (scaled_w, scaled_h) != (sw0, sh0):
                    sprite = pygame.transform.smoothscale(sprite, (scaled_w, scaled_h))
                sw, sh = sprite.get_size()
                draw_x = int(bx - sw // 2)
                draw_y = int(by - sh // 2)
                self.screen.blit(sprite, (draw_x, draw_y))
            else:
                glow = self._get_bullet_visibility_color(bullet.tower_type)
                pygame.draw.circle(self.screen, glow, (int(bx), int(by)), 3)

        # Draw bullet impact effects
        for effect in self.hit_effects:
            ex, ey = effect.pos
            hit_frames = self._get_bullet_frames(
                effect.tower_type, effect.tower_level, "hit"
            )
            if hit_frames:
                frame_index = min(
                    int((effect.elapsed / max(effect.duration, 0.001)) * len(hit_frames)),
                    len(hit_frames) - 1,
                )
                sprite = hit_frames[frame_index]
                sw, sh = sprite.get_size()
                self.screen.blit(sprite, (int(ex - sw // 2), int(ey - sh // 2)))
            else:
                pygame.draw.circle(self.screen, (255, 220, 120), (int(ex), int(ey)), 2)

        for dfx in self.dart_hit_effects:
            strip = self.dart_hit_frames.get(dfx.element)
            if not strip:
                continue
            sprite = strip[dfx.frame_index()]
            w, h = sprite.get_size()
            ax, ay = dfx.anchor
            self.screen.blit(sprite, (int(ax - w // 2), int(ay - h)))

        nw = len(self.waves)
        if self.current_wave_index < nw:
            w_disp = self.current_wave_index + 1
        else:
            w_disp = nw
        lc = self._campaign_level_index_1based()
        ln = len(self.level_ids)
        self._draw_status_hud(
            wave_total=nw, wave_disp=w_disp, level_1based=lc, level_total=ln
        )

    # --- Wave and upgrade helpers ------------------------------------------------

    # --- Wave and upgrade helpers ------------------------------------------------

    def _update_spawning(self, dt: float) -> None:
        if self.current_wave_index >= len(self.waves):
            return
        wave = self.waves[self.current_wave_index]
        spawn_interval = float(wave["spawn_interval"])
        if spawn_interval <= 0.0:
            spawn_interval = 0.9
        spawn_interval = max(spawn_interval, 0.05)
        count = int(wave["count"])
        enemy_type = self.enemy_types[wave["enemy_type"]]

        self.spawn_timer += dt
        max_spawns = count - self.spawned_in_wave
        if max_spawns > 0 and self.spawn_timer >= spawn_interval:
            due = int(self.spawn_timer // spawn_interval)
            n_spawn = min(max_spawns, due)
            self.spawn_timer -= n_spawn * spawn_interval
            for _ in range(n_spawn):
                sprite_id = random.randint(1, 12)
                self.enemies.append(
                    Enemy(enemy_type=enemy_type, path=self.path, hp=enemy_type.max_hp, sprite_id=sprite_id)
                )
                self.spawned_in_wave += 1

        if self.spawned_in_wave >= count and not any(not e.dead for e in self.enemies):
            # Wave finished; advance to next if any.
            self.current_wave_index += 1
            self.spawned_in_wave = 0
            self.spawn_timer = 0.0

    def _on_enemy_killed(self) -> None:
        self.kill_count += 1
        applied = self.upgrades.add_kill_points(1)
        for milestone in applied:
            idx = self.upgrades.apply_to_towers(self.towers, milestone)
            if idx is not None:
                self.towers[idx].spawn_anim_start_time = self.time

    # --- Dart splash damage (no separate VFX ring) -------------------------------

    def _apply_dart_aoe_damage(self, center: tuple[float, float], radius: float, damage: float) -> None:
        hx, hy = center
        r2 = radius * radius
        for enemy in self.enemies:
            if enemy.dead or enemy.reached_end:
                continue
            ex, ey = enemy.pos
            dx = ex - hx
            dy = ey - hy
            if dx * dx + dy * dy <= r2:
                enemy.apply_damage(damage, self.time)

    def _apply_dart_hits(self, dart_hits) -> None:
        # dart_hits is now a list of tuples (dart_index, x, y)
        for dart_index, x, y in dart_hits:
            if x < 0 or y < 0:
                continue
            # Pause once on the third valid dart hit (not on every later hit).
            self.dart_hits_count += 1
            if self.dart_hits_count == 3:
                self.pending_dart_pause = True
            element = element_key_for_dart_index(dart_index)
            strip = self.dart_hit_frames.get(element)
            center = (float(x), float(y))
            r = self.upgrades.aoe_radius
            dmg = self.upgrades.aoe_damage
            if strip:
                self.dart_hit_effects.append(
                    DartHitEffect(
                        anchor=center,
                        element=element,
                        frame_count=len(strip),
                        radius=r,
                        damage=dmg,
                    )
                )
            else:
                self._apply_dart_aoe_damage(center, r, dmg)

    def _update_kill_counts(self) -> None:
        for enemy in self.enemies:
            if enemy.dead and not enemy.counted_kill:
                enemy.counted_kill = True
                self._on_enemy_killed()

    def _render_game_over(self) -> None:
        self.screen.fill((30, 0, 0))
        self._blit_shadowed_center(50, "Defeat", (255, 200, 200))
        self._blit_shadowed_center(GAME_AREA_HEIGHT - 14, "Button: Retry", (220, 180, 180))

    def _get_bullet_frames(self, tower_type: str, tower_level: int, anim_type: str):
        frames = self.bullet_sprite_cache.get((tower_type, tower_level, anim_type), [])
        if not frames and tower_level > 1:
            frames = self.bullet_sprite_cache.get((tower_type, 1, anim_type), [])
        return frames

    def _tower_spawn_scale_and_progress(self, tower: Tower) -> tuple[float, float | None]:
        """Scale for unlock pop-in (1.0 = normal). Second value is ring phase in [0,1) or None."""
        if tower.spawn_anim_start_time < 0.0:
            return 1.0, None
        p = (self.time - tower.spawn_anim_start_time) / self.TOWER_SPAWN_DURATION
        if p >= 1.0:
            return 1.0, None
        p = max(0.0, min(1.0, p))
        eased = 1.0 - (1.0 - p) ** 3
        scale = 0.22 + 0.78 * eased
        return scale, p

    def _draw_tower_unlock_rings(self, x: float, y: float, p: float) -> None:
        ix, iy = int(x), int(y)
        alpha_outer = max(0, min(255, int(200 * (1.0 - p))))
        alpha_inner = max(0, min(255, int(140 * (1.0 - p) ** 1.2)))
        r_outer = max(1, int(4 + p * 20))
        r_inner = max(1, int(2 + p * 12))
        for radius, alpha, rgb in (
            (r_outer, alpha_outer, (255, 230, 120)),
            (r_inner, alpha_inner, (255, 255, 255)),
        ):
            if alpha <= 0:
                continue
            d = radius * 2 + 4
            ring = pygame.Surface((d, d), pygame.SRCALPHA)
            pygame.draw.circle(
                ring,
                (*rgb, alpha),
                (d // 2, d // 2),
                radius,
                1,
            )
            self.screen.blit(ring, (ix - d // 2, iy - d // 2))

    def _should_rotate_bullet_fly_sprite(self, tower_type: str) -> bool:
        # Lightning sprites read better as unrotated beam-like effects.
        return tower_type in {"archer", "frost", "cannon"}

    def _get_bullet_visibility_color(self, tower_type: str) -> tuple[int, int, int]:
        color_by_type = {
            "archer": (255, 240, 90),
            "frost": (120, 235, 255),
            "cannon": (255, 150, 90),
            "lightning": (210, 190, 255),
        }
        return color_by_type.get(tower_type, (255, 255, 200))
