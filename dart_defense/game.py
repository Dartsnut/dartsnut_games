import os
import random
import pygame

from enemy import Enemy, EnemyType
from level_loader import load_level
from tower import Tower
from bullet import Bullet
from upgrades import UpgradeMilestone, UpgradeTrack
from aoe import AoE
from asset_manager import AssetManager

# Grid constants
CELL_WIDTH = 32
CELL_HEIGHT = 16
GRID_WIDTH = 4
GRID_HEIGHT = 8
GAME_AREA_HEIGHT = 128  # Top 128 pixels for game, bottom 32 for UI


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


class DartDefenseGame:
    """Core Dart Defense game loop and state container."""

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
        
        # Cache enemy sprite frames for fast lookup during rendering
        # Format: {(sprite_id, anim_type): [frames]}
        self.enemy_sprite_cache = {}
        for sprite_id in range(1, 13):  # Sprites 1-12
            for anim_type in ("walking", "destroy"):
                frames = self.asset_manager.get_enemy_sprite_frames(sprite_id, anim_type)
                if frames:
                    self.enemy_sprite_cache[(sprite_id, anim_type)] = frames

        # Level data
        level = load_level("level1")
        # Path is now in cell coordinates: [[col, row], ...]
        # Clamp path cells to valid grid bounds
        self.path_cells = []
        for col, row in level["path"]:
            col = max(0, min(GRID_WIDTH - 1, int(col)))
            row = max(0, min(GRID_HEIGHT - 1, int(row)))
            self.path_cells.append((col, row))
        # Convert cell coordinates to pixel path for enemy movement
        self.path = [cell_to_pixel(col, row) for col, row in self.path_cells]

        # Enemy types
        self.enemy_types = {
            name: EnemyType(name=name, speed=spec["speed"], max_hp=spec["max_hp"])
            for name, spec in level["enemy_types"].items()
        }

        # Waves
        self.waves = level["waves"]
        self.current_wave_index = 0
        self.spawn_timer = 0.0
        self.spawned_in_wave = 0

        # Towers (now using cell coordinates)
        self.towers = [
            Tower(
                pos=cell_to_pixel(int(spec["col"]), int(spec["row"])),
                range=float(spec["range"]),
                fire_rate=float(spec["fire_rate"]),
                damage=float(spec["damage"]),
                active=False,
            )
            for spec in level["tower_spawns"]
        ]

        # Ensure the first tower is active from the start so bullets are visible
        # even before any upgrades unlock additional towers.
        if self.towers:
            self.towers[0].active = True

        # Upgrades
        milestones: list[UpgradeMilestone] = []
        for raw in level["upgrade_milestones"]:
            params = dict(raw)
            kill_points = int(params.pop("kill_points"))
            kind = params.pop("type")
            milestones.append(
                UpgradeMilestone(kill_points=kill_points, kind=kind, params=params)
            )
        self.upgrades = UpgradeTrack(milestones)

        # Runtime entities
        self.enemies: list[Enemy] = []
        self.bullets: list[Bullet] = []
        self.aoe_effects: list[AoE] = []
        self.lives: int = 10
        self.kill_count: int = 0

        # Count dart hits in the current run to support pausing after 3 hits.
        self.dart_hits_count: int = 0

        # Animation state for start/end sprites
        self.start_anim_start_time: float = -1.0  # -1 means not playing
        self.end_anim_start_time: float = -1.0  # -1 means not playing
        self.prev_enemy_count: int = 0  # Track enemy count to detect spawns

        # Build tilemap from path
        self.tilemap, self.start_pos, self.end_pos = self._build_tilemap()

        # Simple UI font (PICO-8)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        pico8_path = os.path.join(base_dir, "..", "minigolf", "PICO-8.ttf")
        if os.path.exists(pico8_path):
            # slightly smaller pico-8 font for a more compact HUD
            self.font = pygame.font.Font(pico8_path, 6)
        else:
            # Fallback to default font if the PICO-8 font asset is not available
            self.font = pygame.font.SysFont(None, 12)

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

    def render(self):
        """Render current game state using simple colored shapes."""
        if self.state == GameState.MENU:
            self._render_menu()
        elif self.state == GameState.PLAY:
            self._render_play()
        elif self.state == GameState.PAUSED:
            self._render_play()
        elif self.state == GameState.GAME_OVER:
            self._render_game_over()

    # --- Internal state handlers -------------------------------------------------

    def _update_menu(self, button_releases):
        if any(button_releases.values()):
            self.state = GameState.PLAY

    def _update_play(self, dt, dart_hits, button_releases):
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
        
        # Check for enemies that died from bullet damage and set destroy animation time
        for enemy in self.enemies:
            if enemy.dead and enemy.destroy_anim_start_time < 0:
                enemy.destroy_anim_start_time = self.time

        # Remove dead bullets
        self.bullets = [b for b in self.bullets if b.alive]
        
        # Remove dead enemies only after destroy animation completes
        # Destroy animation duration = 5 frames / 8 fps ≈ 0.625 seconds
        ANIMATION_FPS = 8
        DESTROY_ANIM_DURATION = 5.0 / ANIMATION_FPS  # 0.625 seconds
        alive_enemies = []
        for enemy in self.enemies:
            if enemy.reached_end:
                # Remove enemies that reached the end immediately
                continue
            if enemy.dead:
                # Keep dead enemies until destroy animation completes
                if enemy.destroy_anim_start_time >= 0:
                    elapsed = self.time - enemy.destroy_anim_start_time
                    if elapsed >= DESTROY_ANIM_DURATION:
                        # Animation finished, remove enemy
                        continue
                # Animation still playing, keep enemy
            alive_enemies.append(enemy)
        self.enemies = alive_enemies

        # Apply dart hit AoE effects
        self._apply_dart_hits(dart_hits)
        self._update_aoe(dt)

        # Count any new kills from towers or AoE
        self._update_kill_counts()

        # Simple quit: any button press in play also ends the game
        if any(button_releases.values()):
            self.state = GameState.GAME_OVER

    def _update_game_over(self, button_releases):
        if any(button_releases.values()):
            self.state = GameState.PLAY
            # Simple reset by reinitialising core fields
            # Note: This will reset animation states as well
            self.__init__(self.screen, self.config)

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

    def _render_menu(self):
        self.screen.fill((10, 10, 30))
        text = self.font.render("press any button to start", True, (255, 255, 255))
        self.screen.blit(text, (8, self.height // 2 - 4))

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

        # Draw towers
        base_img = self.asset_manager.get_image("tower_base")
        for tower in self.towers:
            x, y = tower.pos
            # Draw tower base sprite on the tile, if available
            if base_img:
                base_w, base_h = base_img.get_size()
                base_x = int(x - base_w // 2)
                base_y = int(y - base_h // 2)
                self.screen.blit(base_img, (base_x, base_y))
            # Simple tower body on top of the base
            color = (80, 80, 80) if not tower.active else (0, 180, 255)
            pygame.draw.circle(self.screen, color, (int(x), int(y)), 4)

        # Draw bullets
        for bullet in self.bullets:
            bx, by = bullet.pos
            pygame.draw.rect(self.screen, (255, 255, 0), (bx - 1, by - 1, 2, 2))

        # Draw enemies with sprites (optimized with cached frames)
        ANIMATION_FPS = 8  # Frames per second for sprite animations
        for enemy in self.enemies:
            ex, ey = int(enemy.pos[0]), int(enemy.pos[1])
            
            # Use cached frames instead of asset manager lookup
            anim_type = "destroy" if enemy.dead else "walking"
            frames = self.enemy_sprite_cache.get((enemy.sprite_id, anim_type))
            
            if not frames:
                # Fallback: draw circle if sprite not found
                pygame.draw.circle(self.screen, (255, 60, 60), (ex, ey), 3)
                continue
            
            # Calculate frame index
            if enemy.dead:
                if enemy.destroy_anim_start_time >= 0:
                    elapsed = self.time - enemy.destroy_anim_start_time
                    frame_index = min(int(elapsed * ANIMATION_FPS), len(frames) - 1)
                else:
                    frame_index = len(frames) - 1
            else:
                frame_index = int(self.time * ANIMATION_FPS) % len(frames)
            
            sprite = frames[frame_index]
            
            # Center sprite on enemy position and move anchor up by 4px
            sprite_w, sprite_h = sprite.get_size()
            sprite_x = ex - sprite_w // 2
            sprite_y = ey - sprite_h // 2 - 4
            self.screen.blit(sprite, (sprite_x, sprite_y))
            
            # Debug: draw current HP above the enemy (optional, can be removed)
            if not enemy.dead:
                hp_text = self.font.render(str(enemy.hp), True, (255, 255, 255))
                text_rect = hp_text.get_rect(center=(ex, ey - sprite_h // 2 - 4 - 4))
                self.screen.blit(hp_text, text_rect)

        # Draw AoE circles
        for aoe in self.aoe_effects:
            cx, cy = aoe.center
            pygame.draw.circle(
                self.screen, (0, 255, 120), (int(cx), int(cy)), int(aoe.radius), 1
            )

        # UI text (in bottom 32 pixels)
        info = f"lives: {self.lives}  kills: {self.kill_count}"
        label = self.font.render(info, True, (255, 255, 255))
        self.screen.blit(label, (2, GAME_AREA_HEIGHT + 2))

    # --- Wave and upgrade helpers ------------------------------------------------

    # --- Wave and upgrade helpers ------------------------------------------------

    def _update_spawning(self, dt: float) -> None:
        if self.current_wave_index >= len(self.waves):
            return
        wave = self.waves[self.current_wave_index]
        spawn_interval = float(wave["spawn_interval"])
        count = int(wave["count"])
        enemy_type = self.enemy_types[wave["enemy_type"]]

        self.spawn_timer += dt
        while self.spawn_timer >= spawn_interval and self.spawned_in_wave < count:
            self.spawn_timer -= spawn_interval
            # Randomly assign sprite ID (1-12)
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
            self.upgrades.apply_to_towers(self.towers, milestone)

    # --- AoE helpers -------------------------------------------------------------

    def _apply_dart_hits(self, dart_hits) -> None:
        # dart_hits is now a list of tuples (dart_index, x, y)
        for dart_index, x, y in dart_hits:
            if x < 0 or y < 0:
                continue
            # Track total number of valid dart hits and pause after three.
            self.dart_hits_count += 1
            if self.dart_hits_count >= 3:
                self.state = GameState.PAUSED
            # Create an AoE centered at hit with current upgrade radius/damage.
            aoe = AoE(
                center=(float(x), float(y)),
                radius=self.upgrades.aoe_radius,
                damage=self.upgrades.aoe_damage,
            )
            # Immediate damage application on enemies inside radius
            hx, hy = aoe.center
            r2 = aoe.radius * aoe.radius
            for enemy in self.enemies:
                if enemy.dead or enemy.reached_end:
                    continue
                ex, ey = enemy.pos
                dx = ex - hx
                dy = ey - hy
                if dx * dx + dy * dy <= r2:
                    enemy.apply_damage(aoe.damage, self.time)
            self.aoe_effects.append(aoe)

    def _update_aoe(self, dt: float) -> None:
        for aoe in self.aoe_effects:
            aoe.update(dt)
        self.aoe_effects = [a for a in self.aoe_effects if a.alive]

    def _update_kill_counts(self) -> None:
        for enemy in self.enemies:
            if enemy.dead and not enemy.counted_kill:
                enemy.counted_kill = True
                self._on_enemy_killed()

    def _render_game_over(self):
        self.screen.fill((30, 0, 0))
