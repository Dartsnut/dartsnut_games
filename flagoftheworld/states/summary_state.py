"""Summary state implementation."""

import os
import pygame

from states.base_state import BaseState
from state_constants import TITLE
from dart_colors import COLOR_RGB


ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
)


class SummaryState(BaseState):
    """Summary state - shows final results after all questions."""

    def __init__(self):
        """Initialize summary state."""
        super().__init__()
        self.summary_data = None
        self.auto_transition_timer = 0.0
        # Win animation state
        self.win_animations = {}  # color_name -> [Surface, ...]
        self.win_anim_color_name = None
        self.win_anim_frame_index = 0
        self.win_anim_timer = 0.0
        self.win_anim_active = False

    def on_enter(self):
        """Reset summary state when entering."""
        self.summary_data = None
        self.auto_transition_timer = 0.0
        self.data.clear()
        # Reset animation state but keep cached frames
        self.win_anim_color_name = None
        self.win_anim_frame_index = 0
        self.win_anim_timer = 0.0
        self.win_anim_active = False

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update summary state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Get summary data from state manager
        if state_manager and self.summary_data is None:
            settings = state_manager.get_settings()
            game_mode = settings.get_game_mode()

            self.summary_data = {
                "game_mode": game_mode,
            }

            if game_mode in ["two_player", "three_player", "four_player"]:
                # Get win counts
                wins = state_manager.get_player_wins()
                self.summary_data["p1_wins"] = wins.get("p1", 0)
                self.summary_data["p2_wins"] = wins.get("p2", 0)
                self.summary_data["p3_wins"] = wins.get("p3", 0)
                self.summary_data["p4_wins"] = wins.get("p4", 0)
                # Get player colors
                p1_color, p2_color, p3_color, p4_color = state_manager.get_player_colors()
                self.summary_data["p1_color"] = p1_color
                self.summary_data["p2_color"] = p2_color
                self.summary_data["p3_color"] = p3_color
                self.summary_data["p4_color"] = p4_color
                # Determine overall winner color for win animation background
                winner_color_name = None
                p1_wins = self.summary_data["p1_wins"]
                p2_wins = self.summary_data["p2_wins"]
                p3_wins = self.summary_data["p3_wins"]
                p4_wins = self.summary_data["p4_wins"]
                
                # Find player with most wins
                max_wins = max(p1_wins, p2_wins, p3_wins, p4_wins)
                if p1_wins == max_wins and p1_color:
                    winner_color_name = self._get_color_name(p1_color)
                elif p2_wins == max_wins and p2_color:
                    winner_color_name = self._get_color_name(p2_color)
                elif p3_wins == max_wins and p3_color:
                    winner_color_name = self._get_color_name(p3_color)
                elif p4_wins == max_wins and p4_color:
                    winner_color_name = self._get_color_name(p4_color)
                self._start_win_animation(winner_color_name)
            else:
                # Single player - get time stats
                self.summary_data["total_time"] = state_manager.get_total_time()
                self.summary_data["average_time"] = state_manager.get_average_time()
                self.summary_data["question_count"] = len(state_manager.question_times)
                # No color-specific winner in single-player mode
                self._start_win_animation(None)

        # Auto-transition to title after 5 seconds
        self.auto_transition_timer += dt
        if self.auto_transition_timer >= 5.0 and state_manager:
            state_manager.set_state(TITLE)

        # Also allow manual transition with A button
        if button_events.get("btn_a", False) and state_manager:
            state_manager.set_state(TITLE)

    def render(self, main_display, secondary_display, get_font):
        """Render summary state."""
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

        if not self.summary_data:
            font = get_font(12)
            text = font.render("loading...", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        game_mode = self.summary_data.get("game_mode", "two_player")
        title_font = get_font(12)
        score_font = get_font(10)
        small_font = get_font(8)

        if game_mode in ["two_player", "three_player", "four_player"]:
            # Multi-player mode: Show win counts
            p1_wins = self.summary_data.get("p1_wins", 0)
            p2_wins = self.summary_data.get("p2_wins", 0)
            p3_wins = self.summary_data.get("p3_wins", 0)
            p4_wins = self.summary_data.get("p4_wins", 0)
            p1_color = self.summary_data.get("p1_color")
            p2_color = self.summary_data.get("p2_color")
            p3_color = self.summary_data.get("p3_color")
            p4_color = self.summary_data.get("p4_color")

            # Determine which players are active
            players_data = []
            if game_mode == "two_player":
                players_data = [
                    ("p1", p1_wins, p1_color),
                    ("p2", p2_wins, p2_color),
                ]
            elif game_mode == "three_player":
                players_data = [
                    ("p1", p1_wins, p1_color),
                    ("p2", p2_wins, p2_color),
                    ("p3", p3_wins, p3_color),
                ]
            elif game_mode == "four_player":
                players_data = [
                    ("p1", p1_wins, p1_color),
                    ("p2", p2_wins, p2_color),
                    ("p3", p3_wins, p3_color),
                    ("p4", p4_wins, p4_color),
                ]

            # Find winner(s)
            max_wins = max(wins for _, wins, _ in players_data)
            winners = [player for player, wins, _ in players_data if wins == max_wins]
            
            # Determine winner text and color
            if len(winners) == 1:
                winner_player = winners[0]
                winner_color = None
                for player, wins, color in players_data:
                    if player == winner_player:
                        winner_color = color
                        break
                winner_name = self._get_color_name(winner_color) if winner_color else winner_player
                winner_text = f"{winner_name} wins!"
                winner_display_color = winner_color if winner_color else (255, 255, 255)
            else:
                winner_text = "tie game!"
                winner_display_color = (255, 255, 255)

            # Render winner
            title = title_font.render(winner_text, False, winner_display_color)
            title_rect = title.get_rect(center=(64, 20))
            main_display.blit(title, title_rect)

            # Render scores for all players
            y_start = 45
            y_spacing = 20
            for i, (player, wins, color) in enumerate(players_data):
                player_name = self._get_color_name(color) if color else player
                player_text = score_font.render(
                    f"{player_name}: {wins}",
                    False,
                    color if color else (255, 255, 255),
                )
                player_rect = player_text.get_rect(center=(64, y_start + i * y_spacing))
                main_display.blit(player_text, player_rect)

        else:
            # Single player mode: Show time stats
            total_time = self.summary_data.get("total_time", 0.0)
            average_time = self.summary_data.get("average_time", 0.0)
            question_count = self.summary_data.get("question_count", 0)

            # Render title
            title = title_font.render("game complete!", False, (255, 255, 255))
            title_rect = title.get_rect(center=(64, 30))
            main_display.blit(title, title_rect)

            # Render total time
            total_text = score_font.render(
                f"total: {total_time:.2f}s", False, (255, 255, 255)
            )
            total_rect = total_text.get_rect(center=(64, 60))
            main_display.blit(total_text, total_rect)

            # Render average time
            avg_text = score_font.render(
                f"avg: {average_time:.2f}s", False, (255, 255, 255)
            )
            avg_rect = avg_text.get_rect(center=(64, 80))
            main_display.blit(avg_text, avg_rect)

            # Render question count
            count_text = small_font.render(
                f"{question_count} questions", False, (200, 200, 200)
            )
            count_rect = count_text.get_rect(center=(64, 100))
            main_display.blit(count_text, count_rect)

        # Render auto-transition hint
        hint_text = small_font.render("auto-continue...", False, (150, 150, 150))
        hint_rect = hint_text.get_rect(center=(64, 115))
        main_display.blit(hint_text, hint_rect)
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
        if not rgb:
            return "player"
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
        # Disable animation for ties or unknown colors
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

