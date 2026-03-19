"""Title state implementation."""

import math
import os
import pygame
from states.base_state import BaseState
from state_constants import PLAY


class TitleState(BaseState):
    """Title screen state with player count selection."""

    def __init__(self):
        """Initialize title state."""
        super().__init__()
        self.data["breath_timer"] = 0.0
        self._load_images()

    def on_enter(self):
        """Initialize title state when entering."""
        # Play title background music (loop)
        open_bgm_path = self.data.get("open_bgm_path")
        if open_bgm_path:
            if os.path.exists(open_bgm_path):
                try:
                    pygame.mixer.music.stop()
                    pygame.mixer.music.load(open_bgm_path)
                    pygame.mixer.music.play(-1)  # Loop indefinitely
                    print(f"Playing title BGM: {open_bgm_path}")
                except Exception as e:
                    print(f"Error playing title BGM: {e}")
            else:
                print(f"Title BGM file not found: {open_bgm_path}")
        else:
            print("Warning: open_bgm_path not set in title state data")

    def _load_images(self):
        """Load and scale images for title screen."""
        # Get base directory
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        assets_dir = os.path.join(base_dir, "assets")

        # Load and scale stage_banner.png to 128 width
        banner_path = os.path.join(assets_dir, "stage_banner.png")
        if os.path.exists(banner_path):
            banner_img = pygame.image.load(banner_path).convert_alpha()
            orig_w, orig_h = banner_img.get_size()
            # Scale to 128 width, maintaining aspect ratio
            new_h = int(orig_h * (128 / orig_w))
            self.banner_img = pygame.transform.scale(banner_img, (128, new_h))
        else:
            self.banner_img = None

        # Load and scale trees.png to 128 width
        trees_path = os.path.join(assets_dir, "trees.png")
        if os.path.exists(trees_path):
            trees_img = pygame.image.load(trees_path).convert_alpha()
            orig_w, orig_h = trees_img.get_size()
            # Scale to 128 width, maintaining aspect ratio
            new_h = int(orig_h * (128 / orig_w))
            self.trees_img = pygame.transform.scale(trees_img, (128, new_h))
        else:
            self.trees_img = None

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update title state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Update breathing animation timer
        self.data["breath_timer"] += 0.05 * (dt * 60.0)

        # Check for button A to start game
        if button_events.get("btn_a", False) and state_manager:
            state_manager.set_state(PLAY)

    def render(self, main_display, secondary_display, get_font):
        """Render title screen."""
        # Clear displays
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        # Render stage_banner.png at the top
        if hasattr(self, "banner_img") and self.banner_img:
            main_display.blit(self.banner_img, (0, 0))

        # Render trees.png at the bottom
        if hasattr(self, "trees_img") and self.trees_img:
            trees_y = 128 - self.trees_img.get_height()
            main_display.blit(self.trees_img, (0, trees_y))

        # Render title
        title_font = get_font(14)
        title_text = title_font.render("fruit havoc", False, (255, 255, 255))
        title_rect = title_text.get_rect(center=(64, 50))
        main_display.blit(title_text, title_rect)

        # Render "press a to start" with breathing animation
        breath_timer = self.data.get("breath_timer", 0.0)
        alpha = int(128 + 127 * math.sin(breath_timer))
        alpha = max(1, min(255, alpha))

        start_font = get_font(6)
        start_text = start_font.render("press a to start", False, (255, 255, 255))
        start_text.set_alpha(alpha)
        start_rect = start_text.get_rect(center=(64, 90))
        main_display.blit(start_text, start_rect)
