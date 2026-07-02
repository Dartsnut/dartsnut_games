"""Title state implementation."""

import math
from pathlib import Path

import pygame
from states.base_state import BaseState
from state_constants import SETTINGS, REGISTER, COUNT_DOWN


class TitleState(BaseState):
    """Title screen state."""

    def __init__(self):
        """Initialize title state."""
        super().__init__()
        self.data["breath_timer"] = 0.0
        self.data["selected_option"] = 0  # 0 = Start, 1 = Settings
        self._title_bg = None
        self._title_bg_load_attempted = False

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
                if settings.get_game_mode() == "two_player":
                    state_manager.set_state(REGISTER)
                else:
                    state_manager.set_state(COUNT_DOWN)
            else:
                # Go to settings
                state_manager.set_state(SETTINGS)

    def render(self, main_display, secondary_display, get_font):
        """Render title screen with breathing animation."""
        # Load the title background once; keep a solid fallback color if unavailable.
        if not self._title_bg_load_attempted:
            self._title_bg_load_attempted = True
            try:
                bg_path = Path(__file__).resolve().parent.parent / "title_bg.png"
                self._title_bg = pygame.image.load(str(bg_path))
            except (pygame.error, FileNotFoundError):
                self._title_bg = None

        # Render title background.
        main_display.fill((20, 20, 40))
        if self._title_bg is not None:
            main_display.blit(self._title_bg, (0, 0))

        # Render menu options
        menu_font = get_font(10)
        selected = self.data.get("selected_option", 0)

        # Use high-contrast colors with a shadow for readability over busy backgrounds.
        shadow_color = (0, 0, 0)
        start_color = (80, 255, 255) if selected == 0 else (245, 245, 245)
        start_text = menu_font.render("start", False, start_color)
        start_shadow = menu_font.render("start", False, shadow_color)
        start_rect = start_text.get_rect(center=(64, 78))
        main_display.blit(start_shadow, (start_rect.x + 1, start_rect.y + 1))
        main_display.blit(start_text, start_rect)

        # Settings option
        settings_color = (80, 255, 255) if selected == 1 else (245, 245, 245)
        settings_text = menu_font.render("settings", False, settings_color)
        settings_shadow = menu_font.render("settings", False, shadow_color)
        settings_rect = settings_text.get_rect(center=(64, 94))
        main_display.blit(settings_shadow, (settings_rect.x + 1, settings_rect.y + 1))
        main_display.blit(settings_text, settings_rect)

        # Render "press a to continue" with breathing animation
        # Calculate alpha using sine wave (range 1-255)
        breath_timer = self.data.get("breath_timer", 0.0)
        alpha = int(128 + 127 * math.sin(breath_timer))
        alpha = max(1, min(255, alpha))  # Clamp to valid range

        prompt_font = get_font(6)
        prompt_text = prompt_font.render("press a to select", False, (255, 250, 220))
        prompt_shadow = prompt_font.render("press a to select", False, shadow_color)
        prompt_text.set_alpha(alpha)
        prompt_shadow.set_alpha(alpha)
        prompt_rect = prompt_text.get_rect(center=(64, 114))
        main_display.blit(prompt_shadow, (prompt_rect.x + 1, prompt_rect.y + 1))
        main_display.blit(prompt_text, prompt_rect)
