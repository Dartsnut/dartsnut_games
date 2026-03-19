"""
Rendering classes for the Splash Game.
"""

import os
import math
import pygame
import numpy as np
from typing import List, Optional
from config import (
    DISPLAY_WIDTH,
    DISPLAY_HEIGHT,
    PLAYFIELD_HEIGHT,
    SCOREBOARD_HEIGHT,
    COLORS,
    SPLASH_GRID_SIZE,
    SCREEN_FLASH_COLOR,
)


class SplashRenderer:
    """Pygame renderer: converts model into pygame surface."""

    def __init__(self) -> None:
        # Load PICO-8 font
        font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
        if os.path.exists(font_path):
            self.font = pygame.font.Font(font_path, 8)
            self.small_font = pygame.font.Font(font_path, 9)
        else:
            # Fallback to default font if PICO-8.ttf not found
            self.font = pygame.font.Font(None, 16)
            self.small_font = pygame.font.Font(None, 13)
        self.color_lut = np.array(COLORS, dtype=np.uint8)

        # Load title background if it exists
        self.title_bg_surface = None
        title_bg_path = os.path.join(os.path.dirname(__file__), "bg.png")
        if os.path.exists(title_bg_path):
            try:
                title_bg_img = pygame.image.load(title_bg_path)
                self.title_bg_surface = pygame.transform.scale(
                    title_bg_img, (DISPLAY_WIDTH, PLAYFIELD_HEIGHT)
                )
            except pygame.error:
                self.title_bg_surface = None

        # Load scoreboard background if it exists
        self.scoreboard_surface = None
        scoreboard_path = os.path.join(os.path.dirname(__file__), "scoreboard.png")
        if os.path.exists(scoreboard_path):
            try:
                scoreboard_img = pygame.image.load(scoreboard_path)
                self.scoreboard_surface = pygame.transform.scale(
                    scoreboard_img, (DISPLAY_WIDTH // 2, SCOREBOARD_HEIGHT)
                )
            except pygame.error:
                self.scoreboard_surface = None

        # Load bullet/bomb spritesheets
        assets_dir = os.path.join(os.path.dirname(__file__), "assets")
        
        # Special bullet frames (small_4.png - 4 horizontal frames)
        self.special_bullet_frames = self._load_spritesheet(
            os.path.join(assets_dir, "small_4.png"), 4
        )
        
        # Explosive bullet frames (bomb_2.png - 2 horizontal frames)
        self.explosive_bullet_frames = self._load_spritesheet(
            os.path.join(assets_dir, "bomb_2.png"), 2
        )
        
        # Bomb frames per color (big_{color}_16.png - 16 horizontal frames each)
        # COLORS order: 0=red, 1=yellow, 2=green, 3=blue
        self.bomb_frames = {
            0: self._load_spritesheet(os.path.join(assets_dir, "big_red_16.png"), 16),
            1: self._load_spritesheet(os.path.join(assets_dir, "big_yellow_16.png"), 16),
            2: self._load_spritesheet(os.path.join(assets_dir, "big_green_16.png"), 16),
            3: self._load_spritesheet(os.path.join(assets_dir, "big_blue_16.png"), 16),
        }
        
        # Animation timing
        self.animation_speed = 200  # ms per frame

    def _load_spritesheet(self, path: str, frame_count: int) -> List[pygame.Surface]:
        """Load a horizontal spritesheet and split into individual frames."""
        frames = []
        if os.path.exists(path):
            try:
                sheet = pygame.image.load(path).convert_alpha()
                frame_width = sheet.get_width() // frame_count
                frame_height = sheet.get_height()
                for i in range(frame_count):
                    frame = sheet.subsurface((i * frame_width, 0, frame_width, frame_height))
                    frames.append(frame)
            except pygame.error:
                pass
        return frames

    def render(
        self,
        screen: pygame.Surface,
        model: "SplashModel",
        special_bullet: Optional["SpecialBullet"] = None,
        animated_splashes: Optional[List["AnimatedSplash"]] = None,
        overlay_text: Optional[str] = None,
        screen_flash_info: Optional[dict] = None,
        bomb: Optional["Bomb"] = None,
        game_elapsed_time: float = 0.0,
        summary_info: Optional[dict] = None,
    ) -> None:
        # Title screen: show background image and overlay, skip gameplay elements
        if overlay_text == "Press A to Start" and self.title_bg_surface is not None:
            # Draw 128x128 background at top-left
            screen.blit(self.title_bg_surface, (0, 0))
            # Draw plain text shifted down by 50px from vertical center
            self._render_title_text(screen, overlay_text, y_offset=50)
            return

        # Summary screen: show winning color and percentage
        if summary_info is not None:
            self._render_summary_screen(screen, summary_info)
            return

        # Clear screen
        screen.fill((0, 0, 0))

        # Render playfield
        self._render_playfield(screen, model)

        # Render special bullet if active
        if special_bullet and special_bullet.active:
            self._render_special_bullet(screen, special_bullet)

        # Render bomb if active
        if bomb and bomb.active:
            self._render_bomb(screen, bomb)

        # Render animated splashes
        if animated_splashes:
            self._render_animated_splashes(screen, animated_splashes)

        # Render scoreboard
        self._render_scoreboard(screen, model)

        # Render progress bar around scoreboard
        self._render_progress_bar(screen, game_elapsed_time)

        # Render overlay if present
        if overlay_text:
            self._render_overlay(screen, overlay_text)

        # Render screen flash effect if active
        if screen_flash_info and screen_flash_info["active"]:
            self._render_screen_flash(screen, screen_flash_info)

    def _render_bomb(self, screen: pygame.Surface, bomb: "Bomb") -> None:
        """Render the bomb using spritesheet animation based on owner color."""
        color_index = bomb.owner_color_index % len(COLORS)
        frames = self.bomb_frames.get(color_index, [])
        if not frames:
            return
        
        x, y = bomb.x, bomb.y
        frame_index = (pygame.time.get_ticks() // self.animation_speed) % len(frames)
        frame = frames[frame_index]
        
        # Center the sprite on the bomb position
        rect = frame.get_rect(center=(x, y))
        screen.blit(frame, rect)

    def _render_playfield(self, screen: pygame.Surface, model: "SplashModel") -> None:
        """Render the main playfield area using efficient numpy array rendering."""
        # Convert the ownership array to RGB colors using vectorized operations
        rgb_array = self.color_lut[model.owners]

        # Create a pygame surface from the numpy array
        playfield_surface = pygame.surfarray.make_surface(rgb_array.swapaxes(0, 1))

        # Blit the entire playfield at once, but only in the playfield area
        screen.blit(playfield_surface, (0, 0))

    def _render_scoreboard(self, screen: pygame.Surface, model: "SplashModel") -> None:
        """Render the scoreboard area."""
        # Draw scoreboard background
        scoreboard_rect = pygame.Rect(
            0, PLAYFIELD_HEIGHT, DISPLAY_WIDTH, SCOREBOARD_HEIGHT
        )
        if self.scoreboard_surface:
            screen.blit(self.scoreboard_surface, (0, PLAYFIELD_HEIGHT))
        else:
            pygame.draw.rect(screen, (50, 50, 50), scoreboard_rect)

        # Draw percentages in 2x2 grid (spanning only half the screen width)
        total = PLAYFIELD_HEIGHT * PLAYFIELD_HEIGHT
        for x_index in range(2):
            for y_index in range(2):
                player_index = y_index * 2 + x_index
                percentage = math.ceil(model.scores[player_index] * 100 / total)
                text = f"{percentage}%"

                # Calculate position - span only half the screen width
                cell_width = DISPLAY_WIDTH // 4  # Half of half screen
                cell_height = SCOREBOARD_HEIGHT // 2
                x_pos = (
                    x_index * cell_width
                    + (cell_width - self.small_font.size(text)[0]) // 2
                    + (2 if x_index == 0 else 0)  # Shift left column right by 2px
                )
                y_pos = (
                    PLAYFIELD_HEIGHT
                    + y_index * cell_height
                    + (cell_height - self.small_font.size(text)[1]) // 2
                    + (2 if y_index == 0 else 0)  # Shift first row down by 2px
                )

                text_surface = self.small_font.render(text, False, (0, 0, 0))
                screen.blit(text_surface, (x_pos, y_pos))

    def _render_overlay(self, screen: pygame.Surface, overlay_text: str) -> None:
        """Render overlay text in the center of the playfield."""
        text_surface = self.font.render(overlay_text, False, (255, 255, 255))
        text_rect = text_surface.get_rect()

        # Draw text centered without any box
        text_rect.center = (DISPLAY_WIDTH // 2, PLAYFIELD_HEIGHT // 2)
        screen.blit(text_surface, text_rect)

    def _render_title_text(
        self, screen: pygame.Surface, text: str, y_offset: int = 0
    ) -> None:
        """Render plain title text centered, moved down by y_offset pixels."""
        # Cycle through rainbow colors over time
        rainbow_colors = [
            (255, 0, 0),
            (255, 165, 0),
            (255, 255, 0),
            (0, 255, 0),
            (0, 0, 255),
            (75, 0, 130),
            (238, 130, 238),
        ]
        color_index = int((pygame.time.get_ticks() * 0.01) % len(rainbow_colors))
        color = rainbow_colors[color_index]
        text_surface = self.font.render(text, False, color)
        text_rect = text_surface.get_rect()
        text_rect.center = (
            DISPLAY_WIDTH // 2,
            PLAYFIELD_HEIGHT // 2 + y_offset,
        )
        screen.blit(text_surface, text_rect)

    def _render_summary_screen(
        self, screen: pygame.Surface, summary_info: dict
    ) -> None:
        """Render the summary screen with winning color and percentage."""
        winner_index = summary_info["winner_index"]
        winner_percentage = summary_info["winner_percentage"]
        winner_color = COLORS[winner_index]
        
        # Fill the main playfield area with the winning color
        playfield_rect = pygame.Rect(0, 0, DISPLAY_WIDTH, PLAYFIELD_HEIGHT)
        pygame.draw.rect(screen, winner_color, playfield_rect)
        
        # Fill the scoreboard area with black
        scoreboard_rect = pygame.Rect(0, PLAYFIELD_HEIGHT, DISPLAY_WIDTH, DISPLAY_HEIGHT - PLAYFIELD_HEIGHT)
        pygame.draw.rect(screen, (0, 0, 0), scoreboard_rect)
        
        # Render percentage text centered on the playfield
        text = f"{winner_percentage}%"
        text_surface = self.font.render(text, False, (255, 255, 255))
        text_rect = text_surface.get_rect()
        text_rect.center = (DISPLAY_WIDTH // 2, PLAYFIELD_HEIGHT // 2)
        
        # Draw text outline (black) for visibility
        outline_surface = self.font.render(text, False, (0, 0, 0))
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx != 0 or dy != 0:
                    outline_rect = text_rect.copy()
                    outline_rect.x += dx
                    outline_rect.y += dy
                    screen.blit(outline_surface, outline_rect)
        
        # Draw main text
        screen.blit(text_surface, text_rect)

    def _render_special_bullet(
        self, screen: pygame.Surface, special_bullet: "SpecialBullet"
    ) -> None:
        """Render the special bullet with different icon styles based on type."""
        if special_bullet.bullet_type == "explosive":
            self._render_explosive_bullet_icon(screen, special_bullet)
        else:
            self._render_normal_bullet_icon(screen, special_bullet)

    def _render_normal_bullet_icon(
        self, screen: pygame.Surface, special_bullet: "SpecialBullet"
    ) -> None:
        """Render normal bullet using spritesheet animation."""
        if not self.special_bullet_frames:
            return
        
        x, y = special_bullet.x, special_bullet.y
        frame_index = (pygame.time.get_ticks() // self.animation_speed) % len(self.special_bullet_frames)
        frame = self.special_bullet_frames[frame_index]
        
        # Center the sprite on the bullet position
        rect = frame.get_rect(center=(x, y))
        screen.blit(frame, rect)

    def _render_explosive_bullet_icon(
        self, screen: pygame.Surface, special_bullet: "SpecialBullet"
    ) -> None:
        """Render explosive bullet using spritesheet animation."""
        if not self.explosive_bullet_frames:
            return
        
        x, y = special_bullet.x, special_bullet.y
        frame_index = (pygame.time.get_ticks() // self.animation_speed) % len(self.explosive_bullet_frames)
        frame = self.explosive_bullet_frames[frame_index]
        
        # Center the sprite on the bullet position
        rect = frame.get_rect(center=(x, y))
        screen.blit(frame, rect)

    def _render_animated_splashes(
        self, screen: pygame.Surface, animated_splashes: List["AnimatedSplash"]
    ) -> None:
        """Render animated splashes that are waiting to appear."""
        # No visual preview - splashes will appear instantly when their time comes
        pass

    def _render_progress_bar(
        self, screen: pygame.Surface, game_elapsed_time: float
    ) -> None:
        """Render a 1px black progress bar around the scoreboard, clockwise from top-left."""
        PROGRESS_DURATION = 180.0  # 3 minutes to complete
        
        # Calculate progress (0.0 to 1.0)
        progress = min(1.0, game_elapsed_time / PROGRESS_DURATION)
        if progress <= 0:
            return
        
        # Scoreboard bounds (half width of display)
        left = 0
        top = PLAYFIELD_HEIGHT
        width = DISPLAY_WIDTH // 2  # Scoreboard is 64px wide
        height = SCOREBOARD_HEIGHT
        right = width - 1
        bottom = top + height - 1
        
        # Total perimeter length
        perimeter = 2 * width + 2 * height
        draw_length = progress * perimeter
        
        color = (0, 0, 0)  # Black
        
        # Draw clockwise: top -> right -> bottom -> left
        remaining = draw_length
        
        # Top edge (left to right)
        if remaining > 0:
            segment_len = min(remaining, width)
            pygame.draw.line(screen, color, (left, top), (left + segment_len - 1, top), 1)
            remaining -= width
        
        # Right edge (top to bottom)
        if remaining > 0:
            segment_len = min(remaining, height)
            pygame.draw.line(screen, color, (right, top), (right, top + segment_len - 1), 1)
            remaining -= height
        
        # Bottom edge (right to left)
        if remaining > 0:
            segment_len = min(remaining, width)
            pygame.draw.line(screen, color, (right, bottom), (right - segment_len + 1, bottom), 1)
            remaining -= width
        
        # Left edge (bottom to top)
        if remaining > 0:
            segment_len = min(remaining, height)
            pygame.draw.line(screen, color, (left, bottom), (left, bottom - segment_len + 1), 1)

    def _render_screen_flash(
        self, screen: pygame.Surface, screen_flash_info: dict
    ) -> None:
        """Render retro-style screen flash effect with bullet type text."""
        # Calculate flash intensity based on time remaining
        progress = screen_flash_info["time_remaining"] / screen_flash_info["duration"]

        # Create smoother fade effect with slower initial decay
        # Use a quadratic curve for more gradual fade
        fade_progress = progress * progress
        intensity = int(255 * fade_progress)

        # Draw full screen flash overlay
        flash_surface = pygame.Surface((DISPLAY_WIDTH, DISPLAY_HEIGHT))
        flash_surface.set_alpha(intensity)
        flash_surface.fill(SCREEN_FLASH_COLOR)
        screen.blit(flash_surface, (0, 0))

        # Draw bullet type text in center with retro styling
        if progress > 0.2:  # Show text for first 80% of flash (longer display)
            bullet_type = screen_flash_info["bullet_type"]

            # Create retro-style text with outline
            text_surface = self.font.render(bullet_type, False, (255, 255, 255))
            text_rect = text_surface.get_rect()
            text_rect.center = (DISPLAY_WIDTH // 2, PLAYFIELD_HEIGHT // 2)

            # Draw text outline (black)
            outline_surface = self.font.render(bullet_type, False, (0, 0, 0))
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    if dx != 0 or dy != 0:
                        outline_rect = text_rect.copy()
                        outline_rect.x += dx
                        outline_rect.y += dy
                        screen.blit(outline_surface, outline_rect)

            # Draw main text
            screen.blit(text_surface, text_rect)
