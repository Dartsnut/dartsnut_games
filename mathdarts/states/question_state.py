"""Question state implementation - main gameplay."""

import pygame
from states.base_state import BaseState
from state_constants import RESULT
from dart_colors import get_dart_color, COLOR_RGB
from math_generator import generate_question


class QuestionState(BaseState):
    """Question state - displays math problem and answer options."""

    # Answer area rectangles
    LEFT_ANSWER_AREA = pygame.Rect(0, 64, 64, 64)  # Left half of bottom
    RIGHT_ANSWER_AREA = pygame.Rect(64, 64, 64, 64)  # Right half of bottom

    def _draw_division_symbol(self, surface, x, y, size=16, color=(255, 255, 255)):
        """Draw a division symbol (÷) at the given position.

        Args:
            surface: Surface to draw on
            x: X coordinate (center)
            y: Y coordinate (center)
            size: Font size (determines symbol size)
            color: Color of the symbol
        """
        # Calculate symbol dimensions based on font size
        line_width = max(1, size // 12)  # Horizontal line width
        line_length = size // 2  # Horizontal line length
        dot_radius = max(1, size // 8)  # Dot radius
        spacing = size // 4  # Space between dot and line

        # Draw horizontal line in the middle
        line_x1 = x - line_length // 2
        line_x2 = x + line_length // 2
        line_y = y
        pygame.draw.line(
            surface, color, (line_x1, line_y), (line_x2, line_y), line_width
        )

        # Draw dot above the line
        dot_y_top = y - spacing
        pygame.draw.circle(surface, color, (x, dot_y_top), dot_radius)

        # Draw dot below the line
        dot_y_bottom = y + spacing
        pygame.draw.circle(surface, color, (x, dot_y_bottom), dot_radius)

    def __init__(self, sound_manager=None):
        """Initialize question state.

        Args:
            sound_manager: Sound manager instance
        """
        super().__init__()
        self.sound_manager = sound_manager
        self.question_data = None
        self.start_time = None
        self.answered = False

    def on_enter(self):
        """Initialize question when entering state."""
        self.answered = False
        self.start_time = None
        self.question_data = None

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update question state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Generate question if not already generated
        if self.question_data is None and state_manager:
            settings = state_manager.get_settings()
            digits = settings.get_digits()
            operations = settings.get_operations()
            self.question_data = generate_question(digits, operations)
            self.start_time = 0.0  # Will be updated each frame

        # Keep per-question HUD data (game mode, colors, win counts) up to date
        if state_manager:
            settings = state_manager.get_settings()
            game_mode = settings.get_game_mode()
            self.data["game_mode"] = game_mode
            if game_mode == "two_player":
                # Player colors
                p1_color, p2_color = state_manager.get_player_colors()
                self.data["p1_color"] = p1_color
                self.data["p2_color"] = p2_color
                # Current win counts
                wins = state_manager.get_player_wins()
                self.data["p1_wins"] = wins.get("p1", 0)
                self.data["p2_wins"] = wins.get("p2", 0)

        # Update timer
        if self.start_time is not None and not self.answered:
            self.start_time += dt

        # Check for dart hits on answer areas
        if not self.answered and self.question_data and dart_hits:
            a, b, operation, correct_answer, wrong_answer, correct_is_left = (
                self.question_data
            )

            for dart_index, x, y in dart_hits:
                # Determine which player hit (for 2-player mode)
                color_name, color_rgb = get_dart_color(dart_index)
                player = None

                if state_manager:
                    settings = state_manager.get_settings()

                    if settings.get_game_mode() == "two_player":
                        # Identify player by color
                        p1_color, p2_color = state_manager.get_player_colors()
                        if p1_color and color_rgb == p1_color:
                            player = "p1"
                        elif p2_color and color_rgb == p2_color:
                            player = "p2"
                        # If color doesn't match either player, player stays None (invalid hit)
                    else:
                        # Single player mode - any color is valid
                        player = "p1"

                # Check if hit is in left answer area
                if self.LEFT_ANSWER_AREA.collidepoint(x, y):
                    is_correct = correct_is_left
                    selected_answer = (
                        correct_answer if correct_is_left else wrong_answer
                    )
                # Check if hit is in right answer area
                elif self.RIGHT_ANSWER_AREA.collidepoint(x, y):
                    is_correct = not correct_is_left
                    selected_answer = (
                        wrong_answer if correct_is_left else correct_answer
                    )
                else:
                    # Hit outside answer areas, ignore
                    continue

                # Record the result
                time_taken = self.start_time if self.start_time is not None else 0.0
                self.data = {
                    "answered": True,
                    "is_correct": is_correct,
                    "player": player,
                    "time_taken": time_taken,
                    "question_data": self.question_data,
                    "selected_answer": selected_answer,
                }
                self.answered = True

                # Play sound
                if self.sound_manager:
                    if is_correct:
                        self.sound_manager.play_sfx("correct")
                    else:
                        self.sound_manager.play_sfx("wrong")

                # Record win/time (only if correct answer)
                if state_manager and is_correct:
                    if (
                        state_manager.get_settings().get_game_mode() == "two_player"
                        and player
                    ):
                        # 2-player mode: record win for the player
                        state_manager.record_win(player)
                    elif state_manager.get_settings().get_game_mode() == "single":
                        # Single player mode: record time
                        state_manager.record_time(time_taken)

                # Transition to result state
                if state_manager:
                    state_manager.set_state(RESULT)

                break  # Only process first hit

    def render(self, main_display, secondary_display, get_font):
        """Render question state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        if not self.question_data:
            # Loading state
            font = get_font(12)
            text = font.render("loading...", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        a, b, operation, correct_answer, wrong_answer, correct_is_left = (
            self.question_data
        )

        # Render math problem on top half (y: 0-64)
        # Use font size 12, with compact spacing to ensure it fits on screen
        problem_font = get_font(12)
        center_y = 32
        space_width = problem_font.size(" ")[0]

        # Render problem text in parts to handle variable digit lengths and division symbol
        # Render first number
        a_text = problem_font.render(str(a), False, (255, 255, 255))
        a_rect = a_text.get_rect()

        # Render operation symbol (or prepare for division symbol)
        if operation == "÷":
            # For division, we'll draw the symbol manually
            op_text = None
            op_width = space_width  # Space width for symbol
        else:
            # Render operation without extra spaces for compact layout
            op_text = problem_font.render(operation, False, (255, 255, 255))
            op_width = op_text.get_width() + space_width  # Single space after operation

        # Render second number
        b_text = problem_font.render(str(b), False, (255, 255, 255))
        b_rect = b_text.get_rect()

        # Render "= ?" part (no space before equals for more compact layout)
        equals_text = problem_font.render("= ?", False, (255, 255, 255))
        equals_rect = equals_text.get_rect()

        # Calculate total width and center position
        total_width = (
            a_rect.width + space_width + op_width + b_rect.width + equals_rect.width
        )

        # If still too wide, use even smaller font
        if total_width > 120:
            problem_font = get_font(10)
            space_width = problem_font.size(" ")[0]
            a_text = problem_font.render(str(a), False, (255, 255, 255))
            a_rect = a_text.get_rect()
            if operation == "÷":
                op_width = space_width
            else:
                op_text = problem_font.render(operation, False, (255, 255, 255))
                op_width = op_text.get_width() + space_width
            b_text = problem_font.render(str(b), False, (255, 255, 255))
            b_rect = b_text.get_rect()
            equals_text = problem_font.render("= ?", False, (255, 255, 255))
            equals_rect = equals_text.get_rect()
            total_width = (
                a_rect.width + space_width + op_width + b_rect.width + equals_rect.width
            )

        start_x = max(2, 64 - total_width // 2)  # Ensure we don't start before x=0

        # Render first number
        a_rect.topleft = (start_x, center_y - a_rect.height // 2)
        main_display.blit(a_text, a_rect)

        # Render operation
        op_x = start_x + a_rect.width + space_width
        if operation == "÷":
            # Draw division symbol
            symbol_x = op_x + space_width // 2
            symbol_size = problem_font.get_height()
            self._draw_division_symbol(
                main_display, symbol_x, center_y, symbol_size, (255, 255, 255)
            )
            op_x += space_width  # Add space after symbol
        else:
            # Render operation text
            main_display.blit(op_text, (op_x, center_y - op_text.get_height() // 2))
            op_x += op_text.get_width() + space_width

        # Render second number
        b_x = op_x
        b_rect.topleft = (b_x, center_y - b_rect.height // 2)
        main_display.blit(b_text, b_rect)

        # Render "= ?" part
        equals_rect.topleft = (
            b_x + b_rect.width,
            center_y - equals_rect.height // 2,
        )
        main_display.blit(equals_text, equals_rect)

        # Draw divider line between problem and answers
        pygame.draw.line(main_display, (100, 100, 100), (0, 64), (128, 64), 2)

        # Render answer options on bottom half (y: 64-128)
        answer_font = get_font(20)

        # Left answer
        left_answer = correct_answer if correct_is_left else wrong_answer
        left_text = answer_font.render(str(left_answer), False, (255, 255, 255))
        left_rect = left_text.get_rect(center=(33, 96))
        main_display.blit(left_text, left_rect)

        # Draw border around left answer area
        pygame.draw.rect(main_display, (150, 150, 150), self.LEFT_ANSWER_AREA, 2)

        # Right answer
        right_answer = wrong_answer if correct_is_left else correct_answer
        right_text = answer_font.render(str(right_answer), False, (255, 255, 255))
        right_rect = right_text.get_rect(center=(97, 96))
        main_display.blit(right_text, right_rect)

        # Draw border around right answer area
        pygame.draw.rect(main_display, (150, 150, 150), self.RIGHT_ANSWER_AREA, 2)

        # Draw vertical divider between answers
        pygame.draw.line(main_display, (100, 100, 100), (64, 64), (64, 128), 2)

        # Render timer and player win counts on secondary display
        if self.start_time is not None:
            # First, render player win counts (two-player mode) as stacked labels
            game_mode = self.data.get("game_mode", "two_player")
            if game_mode == "two_player":
                small_font = get_font(6)
                p1_color = self.data.get("p1_color")
                p2_color = self.data.get("p2_color")
                p1_wins = self.data.get("p1_wins", 0)
                p2_wins = self.data.get("p2_wins", 0)

                def _get_color_name(rgb, default_label):
                    """Map dart RGB to a short color name for labels."""
                    if not rgb:
                        return default_label
                    for name, color_rgb in COLOR_RGB.items():
                        if color_rgb == rgb:
                            display_names = {
                                "red": "red",
                                "yel": "yellow",
                                "gre": "green",
                                "blu": "blue",
                            }
                            return display_names.get(name, name)
                    return default_label

                # Two text rows (one per player), laid out as label/value columns
                p1_name = _get_color_name(p1_color, "p1")
                p2_name = _get_color_name(p2_color, "p2")

                # P1 row
                p1_label = small_font.render(
                    p1_name, False, p1_color if p1_color else (200, 200, 200)
                )
                p1_value = small_font.render(
                    str(p1_wins), False, p1_color if p1_color else (200, 200, 200)
                )
                secondary_display.blit(p1_label, (2, 2))
                p1_value_x = (
                    secondary_display.get_width() - p1_value.get_width() - 2
                )
                secondary_display.blit(p1_value, (p1_value_x, 2))

                # P2 row
                p2_label = small_font.render(
                    p2_name, False, p2_color if p2_color else (200, 200, 200)
                )
                p2_value = small_font.render(
                    str(p2_wins), False, p2_color if p2_color else (200, 200, 200)
                )
                secondary_display.blit(p2_label, (2, 10))
                p2_value_x = (
                    secondary_display.get_width() - p2_value.get_width() - 2
                )
                secondary_display.blit(p2_value, (p2_value_x, 10))

            # Move timer label down to leave room for win counts
            time_font = get_font(8)
            time_text = time_font.render(
                f"{self.start_time:.2f}s", False, (255, 255, 255)
            )
            # Position timer near bottom-right of secondary surface
            timer_y = secondary_display.get_height() - time_font.get_height() - 2
            timer_x = secondary_display.get_width() - time_text.get_width() - 2
            secondary_display.blit(time_text, (timer_x, timer_y))
