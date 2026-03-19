"""Title state implementation."""

import math
from states.base_state import BaseState
from state_constants import REGISTER


class TitleState(BaseState):
    """Title screen state."""

    def __init__(self):
        """Initialize title state."""
        super().__init__()
        self.data["breath_timer"] = 0.0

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
        # Clear main display with dark background
        main_display.fill((20, 20, 40))

        # Render "12 draw" title text centered
        title_font = get_font(16)
        title_text = title_font.render("12 draw", True, (255, 255, 255))
        title_rect = title_text.get_rect(center=(64, 50))
        main_display.blit(title_text, title_rect)

        # Render "press a to continue" with breathing animation
        # Calculate alpha using sine wave (range 1-255)
        breath_timer = self.data.get("breath_timer", 0.0)
        alpha = int(128 + 127 * math.sin(breath_timer))
        alpha = max(1, min(255, alpha))  # Clamp to valid range
        
        prompt_font = get_font(6)
        prompt_text = prompt_font.render("press a to continue", True, (255, 255, 255))
        prompt_text.set_alpha(alpha)
        prompt_rect = prompt_text.get_rect(center=(64, 90))
        main_display.blit(prompt_text, prompt_rect)

