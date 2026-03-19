"""Settings state implementation."""

import math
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
            0  # 0=digits, 1=operations, 2=questions, 3=game_mode, 4=back
        )
        self.data["operation_index"] = 0  # For navigating operations
        self.data["editing_value"] = False
        self.data["blink_timer"] = 0.0  # For blinking selected operator

    def _draw_division_symbol(self, surface, x, y, size=8, color=(255, 255, 255)):
        """Draw a division symbol (÷) at the given position.

        Args:
            surface: Surface to draw on
            x: X coordinate (center)
            y: Y coordinate (center)
            size: Font size (unused, kept for compatibility)
            color: Color of the symbol
        """
        # Fixed pixel values for consistent rendering
        line_width = 2
        line_length = 6
        dot_radius = 1
        spacing = 3  # Distance from center line to dot center

        # Draw horizontal line in the middle (moved up by 1px)
        line_x1 = x - line_length // 2
        line_x2 = x + line_length // 2
        line_y = y - 1
        pygame.draw.line(
            surface, color, (line_x1, line_y), (line_x2, line_y), line_width
        )

        # Draw dot above the line (centered at x)
        dot_y_top = y - spacing
        pygame.draw.circle(surface, color, (x, dot_y_top), dot_radius)

        # Draw dot below the line (centered at x)
        dot_y_bottom = y + spacing
        pygame.draw.circle(surface, color, (x, dot_y_bottom), dot_radius)

    def _draw_addition_symbol(self, surface, x, y, size=8, color=(255, 255, 255)):
        """Draw an addition symbol (+) at the given position.

        Args:
            surface: Surface to draw on
            x: X coordinate (center)
            y: Y coordinate (center)
            size: Font size (unused, kept for compatibility)
            color: Color of the symbol
        """
        # Fixed pixel values for consistent rendering
        line_width = 2
        # 6px line: from x-2 to x+3 (6 pixels: -2, -1, 0, +1, +2, +3)

        # Draw horizontal line in the middle (moved up by 1px)
        line_x1 = x - 2
        line_x2 = x + 3
        line_y = y - 1
        pygame.draw.line(
            surface, color, (line_x1, line_y), (line_x2, line_y), line_width
        )

        # Draw vertical line in the middle (8px long)
        line_y1 = y - 4
        line_y2 = y + 3
        line_x = x
        pygame.draw.line(
            surface, color, (line_x, line_y1), (line_x, line_y2), line_width
        )

    def on_enter(self):
        """Reset settings state when entering."""
        self.data["selected_option"] = 0
        self.data["operation_index"] = 0
        self.data["editing_value"] = False
        self.data["blink_timer"] = 0.0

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

        # Update blink timer
        self.data["blink_timer"] += 0.1 * (dt * 60.0)

        if editing:
            # Editing a value
            if selected == 1:  # Operations editing mode
                # Left/right to navigate between operators
                if button_events.get("btn_left", False):
                    ops = self.settings.available_operations
                    idx = self.data.get("operation_index", 0)
                    self.data["operation_index"] = (idx - 1) % len(ops)
                    self.data["blink_timer"] = 0.0  # Reset blink on selection change
                elif button_events.get("btn_right", False):
                    ops = self.settings.available_operations
                    idx = self.data.get("operation_index", 0)
                    self.data["operation_index"] = (idx + 1) % len(ops)
                    self.data["blink_timer"] = 0.0  # Reset blink on selection change
                # Up/down to toggle enable/disable
                elif button_events.get("btn_up", False) or button_events.get("btn_down", False):
                    ops = self.settings.available_operations
                    idx = self.data.get("operation_index", 0)
                    if idx < len(ops):
                        self.settings.toggle_operation(ops[idx])
                elif button_events.get("btn_a", False):
                    self.data["editing_value"] = False
            else:
                # Other editing modes (digits, questions, game_mode)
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
                self.data["selected_option"] = min(4, selected + 1)
            elif button_events.get("btn_a", False):
                if selected == 4:
                    # Back to title
                    if state_manager:
                        state_manager.set_state(TITLE)
                else:
                    # Start editing
                    self.data["editing_value"] = True
                    # When entering operations edit mode, reset to first operator
                    if selected == 1:
                        self.data["operation_index"] = 0
                        self.data["blink_timer"] = 0.0

    def _increase_value(self, option):
        """Increase value for selected option."""
        if option == 0:  # Digits
            self.settings.set_digits(min(3, self.settings.get_digits() + 1))
        elif option == 2:  # Question count
            self.settings.set_question_count(
                min(50, self.settings.get_question_count() + 5)
            )
        elif option == 3:  # Game mode
            if self.settings.get_game_mode() == "single":
                self.settings.set_game_mode("two_player")
            else:
                self.settings.set_game_mode("single")

    def _decrease_value(self, option):
        """Decrease value for selected option."""
        if option == 0:  # Digits
            self.settings.set_digits(max(1, self.settings.get_digits() - 1))
        elif option == 2:  # Question count
            self.settings.set_question_count(
                max(5, self.settings.get_question_count() - 5)
            )
        elif option == 3:  # Game mode
            if self.settings.get_game_mode() == "two_player":
                self.settings.set_game_mode("single")
            else:
                self.settings.set_game_mode("two_player")

    def render(self, main_display, secondary_display, get_font):
        """Render settings state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        font = get_font(8)
        small_font = get_font(6)
        selected = self.data.get("selected_option", 0)
        editing = self.data.get("editing_value", False)

        y_pos = 20
        line_height = 22

        # Digits
        color = (255, 255, 0) if selected == 0 else (255, 255, 255)
        digits_text = font.render(f"digits: {self.settings.get_digits()}", False, color)
        main_display.blit(digits_text, (10, y_pos))
        if selected == 0 and editing:
            hint = small_font.render("LR to change", False, (150, 150, 150))
            main_display.blit(hint, (10, y_pos + 12))
        y_pos += line_height

        # Operations
        color = (255, 255, 0) if selected == 1 else (255, 255, 255)
        available_ops = self.settings.available_operations
        selected_ops = self.settings.get_operations()
        operation_index = self.data.get("operation_index", 0)
        blink_timer = self.data.get("blink_timer", 0.0)

        # Render "ops: " label
        label_text = font.render("ops: ", False, color)
        main_display.blit(label_text, (10, y_pos))

        # Render all available operations with division symbol drawn manually
        x_pos = 10 + label_text.get_width()
        space_width = font.size(" ")[0]
        font_height = font.get_height()
        center_y = y_pos + font_height // 2
        # Use fixed width for all symbols to ensure proper spacing
        symbol_width = 6

        for i, op in enumerate(available_ops):
            if i > 0:
                # Add space between operations
                x_pos += space_width

            # Determine color: yellow if enabled, grey if disabled
            is_enabled = op in selected_ops
            is_selected = (selected == 1 and editing and i == operation_index)
            
            # Calculate blink alpha for selected operator
            if is_selected:
                alpha = int(128 + 127 * math.sin(blink_timer))
                alpha = max(1, min(255, alpha))
                # Blend between enabled/disabled color based on blink
                if is_enabled:
                    # Blink between yellow and darker yellow
                    base_color = (255, 255, 0)
                    dark_color = (128, 128, 0)
                else:
                    # Blink between grey and darker grey
                    base_color = (150, 150, 150)
                    dark_color = (75, 75, 75)
                
                # Interpolate based on alpha
                blend_factor = alpha / 255.0
                op_color = tuple(
                    int(base_color[j] * blend_factor + dark_color[j] * (1 - blend_factor))
                    for j in range(3)
                )
            else:
                # Not selected: yellow if enabled, grey if disabled
                op_color = (255, 255, 0) if is_enabled else (150, 150, 150)

            if op == "÷":
                # Draw division symbol with consistent width
                symbol_size = font.get_height()
                self._draw_division_symbol(
                    main_display,
                    x_pos + symbol_width // 2,
                    center_y,
                    symbol_size,
                    op_color,
                )
                x_pos += symbol_width
            elif op == "+":
                # Draw addition symbol manually for proper centering
                symbol_size = font.get_height()
                self._draw_addition_symbol(
                    main_display,
                    x_pos + symbol_width // 2,
                    center_y,
                    symbol_size,
                    op_color,
                )
                x_pos += symbol_width
            else:
                # Render normal operation symbol (centered if narrower)
                op_text = font.render(op, False, op_color)
                text_width = op_text.get_width()
                x_offset = (symbol_width - text_width) // 2
                main_display.blit(op_text, (x_pos + x_offset, y_pos))
                x_pos += symbol_width

        if selected == 1 and editing:
            hint = small_font.render("LRselect, UDtoggle", False, (150, 150, 150))
            main_display.blit(hint, (10, y_pos + 12))
        y_pos += line_height

        # Question count
        color = (255, 255, 0) if selected == 2 else (255, 255, 255)
        qcount_text = font.render(
            f"questions: {self.settings.get_question_count()}", False, color
        )
        main_display.blit(qcount_text, (10, y_pos))
        if selected == 2 and editing:
            hint = small_font.render("LR to change", False, (150, 150, 150))
            main_display.blit(hint, (10, y_pos + 12))
        y_pos += line_height

        # Game mode
        color = (255, 255, 0) if selected == 3 else (255, 255, 255)
        mode = self.settings.get_game_mode()
        mode_display = "2 players" if mode == "two_player" else "1 player"
        mode_text = font.render(f"mode: {mode_display}", False, color)
        main_display.blit(mode_text, (10, y_pos))
        if selected == 3 and editing:
            hint = small_font.render("LR to change", False, (150, 150, 150))
            main_display.blit(hint, (10, y_pos + 12))
        y_pos += line_height

        # Back
        color = (255, 255, 0) if selected == 4 else (255, 255, 255)
        back_text = font.render("back", False, color)
        main_display.blit(back_text, (10, y_pos))
