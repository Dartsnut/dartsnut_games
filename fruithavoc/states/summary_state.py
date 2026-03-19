"""Summary state implementation."""

import os
import pygame
from states.base_state import BaseState
from state_constants import TITLE


class SummaryState(BaseState):
    """Summary state - shows final winner based on level wins."""

    def __init__(self):
        """Initialize summary state."""
        super().__init__()
        self.data["final_winner"] = None
        self.data["level_wins"] = []
        self.data["auto_transition_timer"] = 0.0

    def on_enter(self):
        """Initialize summary state when entering."""
        self.data["auto_transition_timer"] = 0.0
        self.data["final_winner"] = None
        self.data["level_wins"] = []
        
        # Play summary music (once, not looped)
        summary_music_path = self.data.get("summary_music_path")
        if summary_music_path and os.path.exists(summary_music_path):
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.load(summary_music_path)
                pygame.mixer.music.play(0)  # Play once
            except Exception as e:
                print(f"Error playing summary music: {e}")

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update summary state logic."""
        if dt is None:
            dt = 1.0 / 60.0

        # Store state_manager reference for render method
        self._state_manager = state_manager

        # Get final winner and level wins from state manager
        if state_manager and self.data["final_winner"] is None:
            players = state_manager.get_players()
            player_wins = state_manager.get_player_wins()

            if players:
                # Find player with most level wins
                max_wins = 0
                winners = []

                for player in players:
                    wins = player_wins.get(player.color_name, 0)
                    if wins > max_wins:
                        max_wins = wins
                        winners = [player]
                    elif wins == max_wins and wins > 0:
                        winners.append(player)

                if winners:
                    # If tie, pick first one (or could show tie message)
                    self.data["final_winner"] = winners[0]
                    # Get all level wins sorted
                    self.data["level_wins"] = sorted(
                        players,
                        key=lambda p: player_wins.get(p.color_name, 0),
                        reverse=True,
                    )

        # Auto-transition to title after 5 seconds
        self.data["auto_transition_timer"] += dt
        if self.data["auto_transition_timer"] >= 5.0 and state_manager:
            state_manager.set_state(TITLE)

        # Also allow manual transition with A button
        if button_events.get("btn_a", False) and state_manager:
            state_manager.set_state(TITLE)

    def render(self, main_display, secondary_display, get_font):
        """Render summary state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        winner = self.data.get("final_winner")
        level_wins = self.data.get("level_wins", [])

        if not winner or not level_wins:
            # Loading state
            font = get_font(12)
            text = font.render("loading...", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        # Render final winner
        title_font = get_font(12)
        winner_text = title_font.render("final winner!", False, (255, 255, 0))
        winner_rect = winner_text.get_rect(center=(64, 20))
        main_display.blit(winner_text, winner_rect)

        # Render winner player
        player_font = get_font(14)
        player_text = player_font.render(
            f"p{winner.player_number}", False, winner.color_rgb
        )
        player_rect = player_text.get_rect(center=(64, 40))
        main_display.blit(player_text, player_rect)

        # Render level wins for all players
        score_font = get_font(10)
        small_font = get_font(8)

        y_start = 60
        player_wins = {}
        if hasattr(self, "_state_manager") and self._state_manager:
            player_wins = self._state_manager.get_player_wins()

        for i, player in enumerate(level_wins):
            y_pos = y_start + i * 18

            # Draw player color and number
            pygame.draw.circle(main_display, player.color_rgb, (20, y_pos), 6)
            num_text = small_font.render(
                f"p{player.player_number}", False, (255, 255, 255)
            )
            num_rect = num_text.get_rect(left=30, centery=y_pos)
            main_display.blit(num_text, num_rect)

            # Draw level wins count
            wins = player_wins.get(player.color_name, 0)
            wins_text = score_font.render(f"{wins} wins", False, (255, 255, 255))
            wins_rect = wins_text.get_rect(right=118, centery=y_pos)
            main_display.blit(wins_text, wins_rect)

        # Render continue hint
        hint_font = get_font(6)
        hint_text = hint_font.render("press a to restart", False, (150, 150, 150))
        hint_rect = hint_text.get_rect(center=(64, 115))
        main_display.blit(hint_text, hint_rect)

        # Render summary text on secondary display
        sec_font = get_font(8)
        sec_text = sec_font.render("end", False, (255, 255, 0))
        sec_rect = sec_text.get_rect(center=(32, 16))
        secondary_display.blit(sec_text, sec_rect)
