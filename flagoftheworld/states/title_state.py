"""Title state implementation."""

import math
from states.base_state import BaseState
from state_constants import SETTINGS, REGISTER, COUNT_DOWN


class TitleState(BaseState):
    """Title screen state."""

    def __init__(self):
        """Initialize title state."""
        super().__init__()
        self.data["breath_timer"] = 0.0
        self.data["selected_option"] = 0  # 0 = Start, 1 = Settings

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
            dt = 1.0 / 60.0  # Default to 60 FPS if dt not provided

        # Update breathing animation timer
        self.data["breath_timer"] += 0.05 * (dt * 60.0)  # Scale to maintain same speed

        # Handle button navigation
        if button_events.get("btn_up", False):
            self.data["selected_option"] = 0
        elif button_events.get("btn_down", False):
            self.data["selected_option"] = 1

        # Check for button A release event
        if button_events.get("btn_a", False) and state_manager:
            if self.data["selected_option"] == 0:
                # Start game
                settings = state_manager.get_settings()
                game_mode = settings.get_game_mode()
                if game_mode in ["two_player", "three_player", "four_player"]:
                    state_manager.set_state(REGISTER)
                else:
                    state_manager.set_state(COUNT_DOWN)
            else:
                # Go to settings
                state_manager.set_state(SETTINGS)

    def render(self, main_display, secondary_display, get_font):
        """Render title screen with breathing animation."""
        # Clear main display with dark background
        main_display.fill((20, 20, 40))

        # Render "flag of world" title text centered
        title_font = get_font(12)
        title_text = title_font.render("flag of world", False, (255, 255, 255))
        title_rect = title_text.get_rect(center=(64, 40))
        main_display.blit(title_text, title_rect)

        # Render menu options
        menu_font = get_font(10)
        selected = self.data.get("selected_option", 0)

        # Start option
        start_color = (255, 255, 0) if selected == 0 else (200, 200, 200)
        start_text = menu_font.render("start", False, start_color)
        start_rect = start_text.get_rect(center=(64, 70))
        main_display.blit(start_text, start_rect)

        # Settings option
        settings_color = (255, 255, 0) if selected == 1 else (200, 200, 200)
        settings_text = menu_font.render("settings", False, settings_color)
        settings_rect = settings_text.get_rect(center=(64, 85))
        main_display.blit(settings_text, settings_rect)

        # Render "press a to continue" with breathing animation
        # Calculate alpha using sine wave (range 1-255)
        breath_timer = self.data.get("breath_timer", 0.0)
        alpha = int(128 + 127 * math.sin(breath_timer))
        alpha = max(1, min(255, alpha))  # Clamp to valid range

        prompt_font = get_font(6)
        prompt_text = prompt_font.render("press a to select", False, (255, 255, 255))
        prompt_text.set_alpha(alpha)
        prompt_rect = prompt_text.get_rect(center=(64, 105))
        main_display.blit(prompt_text, prompt_rect)

