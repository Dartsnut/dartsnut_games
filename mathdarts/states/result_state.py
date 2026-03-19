"""Result state implementation."""

import os
import pygame

from states.base_state import BaseState
from state_constants import QUESTION, SUMMARY
from dart_colors import COLOR_RGB


ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
)


class ResultState(BaseState):
    """Result state - shows winner/time and waits for A button."""

    def __init__(self):
        """Initialize result state."""
        super().__init__()
        self.result_data = None
        # Win animation state
        self.win_animations = {}  # color_name -> [Surface, ...]
        self.win_anim_color_name = None
        self.win_anim_frame_index = 0
        self.win_anim_timer = 0.0
        self.win_anim_active = False
        # Auto-advance timer state
        self.auto_next_timer = None  # Remaining seconds before auto-next
        self.auto_next_paused = False

    def on_enter(self):
        """Reset result state when entering."""
        self.result_data = None
        # Reset animation state but keep cached frames
        self.win_anim_color_name = None
        self.win_anim_frame_index = 0
        self.win_anim_timer = 0.0
        self.win_anim_active = False
        # Reset auto-advance timer
        self.auto_next_timer = None
        self.auto_next_paused = False

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update result state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Get result data from question state
        if state_manager and self.result_data is None:
            question_state = state_manager.states.get(QUESTION)
            if question_state:
                question_data = question_state.get_data()
                if question_data:
                    self.result_data = question_data
                    self.data = question_data.copy()
                    # Store additional info needed for rendering
                    if state_manager:
                        self.data["game_mode"] = (
                            state_manager.get_settings().get_game_mode()
                        )
                        self.data["current_question"] = (
                            state_manager.get_current_question() + 1
                        )
                        self.data["max_questions"] = state_manager.max_questions
                        # Get player colors for display
                        p1_color, p2_color = state_manager.get_player_colors()
                        self.data["p1_color"] = p1_color
                        self.data["p2_color"] = p2_color
                        # Get current win counts for display
                        wins = state_manager.get_player_wins()
                        self.data["p1_wins"] = wins.get("p1", 0)
                        self.data["p2_wins"] = wins.get("p2", 0)
                        # Start win animation background for correct answers in 2P
                        is_correct = self.data.get("is_correct", False)
                        player = self.data.get("player")
                        game_mode = self.data.get("game_mode")
                        winner_color_name = None
                        if (
                            is_correct
                            and game_mode == "two_player"
                            and player in ("p1", "p2")
                        ):
                            if player == "p1" and p1_color:
                                winner_color_name = self._get_color_name(p1_color)
                            elif player == "p2" and p2_color:
                                winner_color_name = self._get_color_name(p2_color)
                        self._start_win_animation(winner_color_name)

        # Initialize auto-next timer when result data becomes available
        if self.result_data is not None and self.auto_next_timer is None:
            # Start 5 second countdown to next question/summary
            self.auto_next_timer = 5.0
            self.auto_next_paused = False

        # Handle A button: toggle pause/resume of auto-next countdown
        if button_events.get("btn_a", False) and self.auto_next_timer is not None:
            self.auto_next_paused = not self.auto_next_paused

        # Update auto-next countdown and transition when it reaches zero
        if (
            self.auto_next_timer is not None
            and not self.auto_next_paused
            and state_manager
        ):
            self.auto_next_timer -= dt
            if self.auto_next_timer <= 0.0:
                # Advance to next question or go to summary
                if state_manager.advance_question():
                    # More questions remain
                    state_manager.set_state(QUESTION)
                else:
                    # All questions complete
                    state_manager.set_state(SUMMARY)

    def render(self, main_display, secondary_display, get_font):
        """Render result state."""
        # Draw animated win background if active, otherwise fallback fill
        if self.win_anim_active and self.win_anim_color_name in self.win_animations:
            frames = self.win_animations.get(self.win_anim_color_name, [])
            if frames:
                frame = frames[self.win_anim_frame_index % len(frames)]
                if frame.get_size() != main_display.get_size():
                    frame = pygame.transform.scale(frame, main_display.get_size())
                main_display.blit(frame, (0, 0))
            else:
                main_display.fill((20, 20, 40))
        else:
            main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        if not self.result_data:
            font = get_font(12)
            text = font.render("waiting...", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        is_correct = self.result_data.get("is_correct", False)
        player = self.result_data.get("player", None)
        time_taken = self.result_data.get("time_taken", 0.0)
        game_mode = self.data.get("game_mode", "two_player")
        current_q = self.data.get("current_question", 1)
        max_q = self.data.get("max_questions", 20)

        # Render result message
        title_font = get_font(12)
        time_font = get_font(10)
        prompt_font = get_font(6)

        if is_correct:
            if game_mode == "two_player" and player:
                # Show which player won
                p1_color = self.data.get("p1_color")
                p2_color = self.data.get("p2_color")

                if player == "p1" and p1_color:
                    color_name = self._get_color_name(p1_color)
                    winner_text = f"{color_name} wins!"
                    winner_color = p1_color
                elif player == "p2" and p2_color:
                    color_name = self._get_color_name(p2_color)
                    winner_text = f"{color_name} wins!"
                    winner_color = p2_color
                else:
                    winner_text = "correct!"
                    winner_color = (0, 255, 0)
            else:
                # Single player mode
                winner_text = "correct!"
                winner_color = (0, 255, 0)
        else:
            winner_text = "wrong!"
            winner_color = (255, 0, 0)

        # Render winner text
        title = title_font.render(winner_text, False, winner_color)
        title_rect = title.get_rect(center=(64, 50))
        main_display.blit(title, title_rect)

        # Render time
        time_text = time_font.render(f"time: {time_taken:.2f}s", False, (255, 255, 255))
        time_rect = time_text.get_rect(center=(64, 75))
        main_display.blit(time_text, time_rect)

        # Render question number
        q_text = time_font.render(
            f"question {current_q}/{max_q}", False, (200, 200, 200)
        )
        q_rect = q_text.get_rect(center=(64, 95))
        main_display.blit(q_text, q_rect)

        # Render countdown / prompt
        # Show integer seconds remaining in range [1, 5] while counting down
        if self.auto_next_timer is not None and self.auto_next_timer > 0.0:
            seconds_left = int(self.auto_next_timer) + 1
            if seconds_left > 5:
                seconds_left = 5
            if seconds_left < 1:
                seconds_left = 1
        else:
            seconds_left = 1

        next_text = prompt_font.render(
            f"next question in {seconds_left}.", False, (200, 200, 200)
        )
        next_rect = next_text.get_rect(center=(64, 105))
        main_display.blit(next_text, next_rect)

        wait_text = prompt_font.render("press a to wait", False, (200, 200, 200))
        wait_rect = wait_text.get_rect(center=(64, 118))
        main_display.blit(wait_text, wait_rect)

        # Render player win counts on secondary display (two-player mode only)
        game_mode = self.data.get("game_mode", "two_player")
        if game_mode == "two_player":
            small_font = get_font(6)
            p1_color = self.data.get("p1_color")
            p2_color = self.data.get("p2_color")
            p1_wins = self.data.get("p1_wins", 0)
            p2_wins = self.data.get("p2_wins", 0)

            # Use two stacked label rows with simple name/value columns
            p1_name = self._get_color_name(p1_color) if p1_color else "p1"
            p2_name = self._get_color_name(p2_color) if p2_color else "p2"

            # P1 row
            p1_label = small_font.render(
                p1_name, False, p1_color if p1_color else (200, 200, 200)
            )
            p1_value = small_font.render(
                str(p1_wins), False, p1_color if p1_color else (200, 200, 200)
            )
            secondary_display.blit(p1_label, (2, 2))
            p1_value_x = secondary_display.get_width() - p1_value.get_width() - 2
            secondary_display.blit(p1_value, (p1_value_x, 2))

            # P2 row
            p2_label = small_font.render(
                p2_name, False, p2_color if p2_color else (200, 200, 200)
            )
            p2_value = small_font.render(
                str(p2_wins), False, p2_color if p2_color else (200, 200, 200)
            )
            secondary_display.blit(p2_label, (2, 10))
            p2_value_x = secondary_display.get_width() - p2_value.get_width() - 2
            secondary_display.blit(p2_value, (p2_value_x, 10))

        # Update win animation timer (8 FPS -> frame every 0.125s)
        if self.win_anim_active and self.win_anim_color_name in self.win_animations:
            frames = self.win_animations.get(self.win_anim_color_name, [])
            if frames:
                # Advance frame every 0.125 seconds
                self.win_anim_timer += 1.0 / 60.0  # Approximate per-frame at 60 FPS
                if self.win_anim_timer >= 0.125:
                    self.win_anim_timer -= 0.125
                    self.win_anim_frame_index = (self.win_anim_frame_index + 1) % len(
                        frames
                    )

    def _get_color_name(self, rgb):
        """Get color name from RGB tuple."""
        for name, color_rgb in COLOR_RGB.items():
            if color_rgb == rgb:
                display_names = {
                    "red": "red",
                    "yel": "yellow",
                    "gre": "green",
                    "blu": "blue",
                }
                return display_names.get(name, name)
        return "player"

    def _start_win_animation(self, color_name):
        """Start or stop win animation based on winning color name."""
        # Disable animation for non-winning / unknown colors
        if color_name in (None, "player"):
            self.win_anim_active = False
            self.win_anim_color_name = None
            self.win_anim_frame_index = 0
            self.win_anim_timer = 0.0
            return

        # Normalize to expected asset folder naming
        color_name = color_name.lower()
        if color_name not in {"red", "yellow", "green", "blue"}:
            self.win_anim_active = False
            self.win_anim_color_name = None
            return

        # Lazily load frames for this color if not already loaded
        if color_name not in self.win_animations:
            folder = f"{color_name}_win_frames"
            folder_path = os.path.join(ASSETS_DIR, folder)
            frames = []
            if os.path.isdir(folder_path):
                # Load all PNG frames in deterministic order
                for filename in sorted(os.listdir(folder_path)):
                    if not filename.lower().endswith(".png"):
                        continue
                    full_path = os.path.join(folder_path, filename)
                    try:
                        image = pygame.image.load(full_path).convert()
                        frames.append(image)
                    except Exception:
                        # Skip problematic frames but continue loading others
                        continue
            self.win_animations[color_name] = frames

        # Activate animation only if we have frames
        if self.win_animations.get(color_name):
            self.win_anim_color_name = color_name
            self.win_anim_frame_index = 0
            self.win_anim_timer = 0.0
            self.win_anim_active = True
        else:
            self.win_anim_active = False
            self.win_anim_color_name = None
