"""Win state implementation."""

import os
import pygame
from states.base_state import BaseState
from state_constants import PLAY, SUMMARY


class WinState(BaseState):
    """Win state - shows level winner and scores."""

    def __init__(self):
        """Initialize win state."""
        super().__init__()
        self.data["winner"] = None
        self.data["scores"] = []
        self.data["auto_transition_timer"] = 0.0

    def on_enter(self):
        """Initialize win state when entering."""
        self.data["auto_transition_timer"] = 0.0
        self.data["winner"] = None
        self.data["scores"] = []
        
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
        """Update win state logic."""
        if dt is None:
            dt = 1.0 / 60.0

        # Store state_manager reference for render method
        self._state_manager = state_manager

        # Get winner and scores from state manager
        if state_manager and self.data["winner"] is None:
            players = state_manager.get_players()
            if players:
                # Find winner (highest score)
                self.data["winner"] = max(players, key=lambda p: p.score)
                # Get all scores sorted
                self.data["scores"] = sorted(
                    players, key=lambda p: p.score, reverse=True
                )
            else:
                # No players registered - level completed but no one played
                # Mark as handled so we don't show loading screen
                self.data["winner"] = None
                self.data["scores"] = []

        # Auto-transition after 3 seconds
        self.data["auto_transition_timer"] += dt
        if self.data["auto_transition_timer"] >= 3.0 and state_manager:
            level = state_manager.get_current_level()
            if level < state_manager.max_level:
                # Advance to next level
                state_manager.advance_level()
                state_manager.set_state(PLAY)
            else:
                # All levels complete, go to summary
                state_manager.set_state(SUMMARY)

        # Also allow manual transition with A button
        if button_events.get("btn_a", False) and state_manager:
            level = state_manager.get_current_level()
            if level < state_manager.max_level:
                state_manager.advance_level()
                state_manager.set_state(PLAY)
            else:
                state_manager.set_state(SUMMARY)

    def render(self, main_display, secondary_display, get_font):
        """Render win state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        winner = self.data.get("winner")
        scores = self.data.get("scores", [])

        # Check if we're still waiting for winner data (initial state)
        if winner is None and not scores and self.data.get("auto_transition_timer", 0.0) < 0.1:
            # Still loading winner data
            font = get_font(12)
            text = font.render("loading...", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return
        
        # If no players participated, show a message and auto-transition faster
        if not winner and not scores:
            font = get_font(10)
            text = font.render("level complete!", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            
            # Show continue hint
            hint_font = get_font(6)
            hint_text = hint_font.render("press a to continue", False, (150, 150, 150))
            hint_rect = hint_text.get_rect(center=(64, 80))
            main_display.blit(hint_text, hint_rect)
            return

        # Render winner
        title_font = get_font(12)
        winner_text = title_font.render(
            f"p{winner.player_number} wins!", False, winner.color_rgb
        )
        winner_rect = winner_text.get_rect(center=(64, 25))
        main_display.blit(winner_text, winner_rect)

        # Render scores
        score_font = get_font(10)
        small_font = get_font(8)

        y_start = 50
        for i, player in enumerate(scores):
            y_pos = y_start + i * 18

            # Draw player number and color
            pygame.draw.circle(main_display, player.color_rgb, (20, y_pos), 6)
            num_text = small_font.render(
                f"p{player.player_number}", False, (255, 255, 255)
            )
            num_rect = num_text.get_rect(left=30, centery=y_pos)
            main_display.blit(num_text, num_rect)

            # Draw score
            score_text = score_font.render(str(player.score), False, (255, 255, 255))
            score_rect = score_text.get_rect(right=118, centery=y_pos)
            main_display.blit(score_text, score_rect)

        # Render continue hint
        hint_font = get_font(6)
        hint_text = hint_font.render("press a to continue", False, (150, 150, 150))
        hint_rect = hint_text.get_rect(center=(64, 115))
        main_display.blit(hint_text, hint_rect)

        # Render level wins on secondary display
        if hasattr(self, "_state_manager") and self._state_manager:
            players = self._state_manager.get_players()
            player_wins = self._state_manager.get_player_wins()
            
            if players:
                score_font = get_font(6)
                # Use 2x2 grid layout similar to play state
                # Top row starts at y=6, bottom row at y=20
                # Left column: x=4, Right column: x=36
                grid_positions = [
                    (4, 6),   # Player 1: top-left
                    (36, 6),  # Player 2: top-right
                    (4, 20),  # Player 3: bottom-left
                    (36, 20), # Player 4: bottom-right
                ]
                
                for i, player in enumerate(players[:4]):  # Max 4 players
                    x, y = grid_positions[i]
                    wins = player_wins.get(player.color_name, 0)
                    
                    # Draw color indicator (smaller, 2px radius)
                    pygame.draw.circle(
                        secondary_display, player.color_rgb, (x, y), 2
                    )
                    # Draw wins count next to color indicator
                    wins_text = score_font.render(
                        f"{wins}", False, (255, 255, 255)
                    )
                    secondary_display.blit(wins_text, (x + 5, y - 3))
        else:
            # Fallback: just show "win" text
            sec_font = get_font(8)
            sec_text = sec_font.render("win", False, (255, 255, 0))
            sec_rect = sec_text.get_rect(center=(32, 16))
            secondary_display.blit(sec_text, sec_rect)
