"""Title state implementation."""

import math
from pathlib import Path
import pygame
from states.base_state import BaseState
from state_constants import REGISTER


class TitleState(BaseState):
    """Title screen state."""

    def __init__(self):
        """Initialize title state."""
        super().__init__()
        self.data["breath_timer"] = 0.0
        self._title_bg = None
        bg_path = Path(__file__).resolve().parent.parent / "title_bg.png"
        try:
            self._title_bg = pygame.image.load(str(bg_path))
        except Exception:
            self._title_bg = None

    def update(self, button_events, dart_hits=None, active_darts=None, state_manager=None, dt=None):
        """Update title state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0  # Default to 60 FPS if dt not provided
        
        # Update breathing animation timer
        self.data["breath_timer"] += 0.05 * (dt * 60.0)  # Scale to maintain same speed
        
        # Check for button A release event
        if button_events.get("btn_a", False) and state_manager:
            state_manager.set_state(REGISTER)

    def render(self, main_display, secondary_display, get_font):
        """Render title screen with breathing animation."""
        # Draw title background image, fallback to solid color if unavailable.
        if self._title_bg is not None:
            main_display.blit(self._title_bg, (0, 0))
        else:
            main_display.fill((20, 20, 40))

        # Render "press a to continue" with breathing animation
        # Calculate alpha using sine wave (range 1-255)
        breath_timer = self.data.get("breath_timer", 0.0)
        alpha = int(128 + 127 * math.sin(breath_timer))
        alpha = max(1, min(255, alpha))  # Clamp to valid range
        
        prompt_font = get_font(6)
        prompt_rect = prompt_font.render(
            "press a to continue", True, (255, 220, 0)
        ).get_rect(center=(64, 100))

        # Shadow improves readability on busy backgrounds.
        shadow_text = prompt_font.render("press a to continue", True, (0, 0, 0))
        shadow_text.set_alpha(alpha)
        main_display.blit(shadow_text, prompt_rect.move(1, 1))

        prompt_text = prompt_font.render("press a to continue", True, (255, 220, 0))
        prompt_text.set_alpha(alpha)
        main_display.blit(prompt_text, prompt_rect)

