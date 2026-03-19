"""Settings state implementation."""

import pygame
from states.base_state import BaseState
from state_constants import TITLE


class SettingsState(BaseState):
    """Settings screen state."""

    def __init__(self, settings):
        """Initialize settings state.

        Args:
            settings: Settings instance to configure
        """
        super().__init__()
        self.settings = settings
        self.data["selected_option"] = (
            0  # 0=questions, 1=game_mode, 2=back
        )
        self.data["editing_value"] = False

    def on_enter(self):
        """Reset settings state when entering."""
        self.data["selected_option"] = 0
        self.data["editing_value"] = False

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update settings state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        selected = self.data.get("selected_option", 0)
        editing = self.data.get("editing_value", False)

        if editing:
            # Editing a value
            if button_events.get("btn_left", False):
                self._decrease_value(selected)
            elif button_events.get("btn_right", False):
                self._increase_value(selected)
            elif button_events.get("btn_a", False):
                self.data["editing_value"] = False
        else:
            # Navigating options
            if button_events.get("btn_up", False):
                self.data["selected_option"] = max(0, selected - 1)
            elif button_events.get("btn_down", False):
                self.data["selected_option"] = min(2, selected + 1)
            elif button_events.get("btn_a", False):
                if selected == 2:
                    # Back to title
                    if state_manager:
                        state_manager.set_state(TITLE)
                else:
                    # Start editing
                    self.data["editing_value"] = True

    def _increase_value(self, option):
        """Increase value for selected option."""
        if option == 0:  # Question count
            self.settings.set_question_count(
                min(50, self.settings.get_question_count() + 5)
            )
        elif option == 1:  # Game mode
            mode = self.settings.get_game_mode()
            if mode == "single":
                self.settings.set_game_mode("two_player")
            elif mode == "two_player":
                self.settings.set_game_mode("three_player")
            elif mode == "three_player":
                self.settings.set_game_mode("four_player")
            else:  # four_player
                self.settings.set_game_mode("single")

    def _decrease_value(self, option):
        """Decrease value for selected option."""
        if option == 0:  # Question count
            self.settings.set_question_count(
                max(5, self.settings.get_question_count() - 5)
            )
        elif option == 1:  # Game mode
            mode = self.settings.get_game_mode()
            if mode == "single":
                self.settings.set_game_mode("four_player")
            elif mode == "two_player":
                self.settings.set_game_mode("single")
            elif mode == "three_player":
                self.settings.set_game_mode("two_player")
            else:  # four_player
                self.settings.set_game_mode("three_player")

    def render(self, main_display, secondary_display, get_font):
        """Render settings state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        font = get_font(8)
        small_font = get_font(6)
        selected = self.data.get("selected_option", 0)
        editing = self.data.get("editing_value", False)

        y_pos = 30
        line_height = 30

        # Question count
        color = (255, 255, 0) if selected == 0 else (255, 255, 255)
        qcount_text = font.render(
            f"questions: {self.settings.get_question_count()}", False, color
        )
        main_display.blit(qcount_text, (10, y_pos))
        if selected == 0 and editing:
            hint = small_font.render("LR to change", False, (150, 150, 150))
            main_display.blit(hint, (10, y_pos + 12))
        y_pos += line_height

        # Game mode
        color = (255, 255, 0) if selected == 1 else (255, 255, 255)
        mode = self.settings.get_game_mode()
        mode_display_map = {
            "single": "1 player",
            "two_player": "2 players",
            "three_player": "3 players",
            "four_player": "4 players"
        }
        mode_display = mode_display_map.get(mode, "1 player")
        mode_text = font.render(f"mode: {mode_display}", False, color)
        main_display.blit(mode_text, (10, y_pos))
        if selected == 1 and editing:
            hint = small_font.render("LR to change", False, (150, 150, 150))
            main_display.blit(hint, (10, y_pos + 12))
        y_pos += line_height

        # Back
        color = (255, 255, 0) if selected == 2 else (255, 255, 255)
        back_text = font.render("back", False, color)
        main_display.blit(back_text, (10, y_pos))

