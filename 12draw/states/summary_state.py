"""Summary state implementation."""

from states.base_state import BaseState
from state_constants import TITLE


class SummaryState(BaseState):
    """Summary state - shows final results after all rounds."""

    def __init__(self):
        """Initialize summary state."""
        super().__init__()
        self.player_wins = None
        self.auto_transition_timer = 0.0

    def on_enter(self):
        """Reset summary state data when entering."""
        self.player_wins = None
        self.auto_transition_timer = 0.0
        self.data.clear()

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

        # Get player wins from state manager
        if state_manager and self.player_wins is None:
            self.player_wins = state_manager.get_player_wins()

        # Auto-transition to title after 5 seconds
        self.auto_transition_timer += dt
        if self.auto_transition_timer >= 5.0 and state_manager:
            state_manager.set_state(TITLE)

    def render(self, main_display, secondary_display, get_font):
        """Render summary state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        if not self.player_wins:
            font = get_font(12)
            text = font.render("loading...", True, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        blue_wins = self.player_wins.get("blu", 0)
        red_wins = self.player_wins.get("red", 0)

        # Determine final winner
        if blue_wins > red_wins:
            winner_text = "blue wins!"
            winner_color = (100, 149, 237)  # Cornflower blue
        elif red_wins > blue_wins:
            winner_text = "red wins!"
            winner_color = (255, 99, 71)  # Tomato red
        else:
            winner_text = "tie!"
            winner_color = (255, 255, 255)

        # Render winner title
        title_font = get_font(16)
        title = title_font.render(winner_text, True, winner_color)
        title_rect = title.get_rect(center=(64, 35))
        main_display.blit(title, title_rect)

        # Render score summary
        score_font = get_font(12)
        
        # Blue score
        blue_text = score_font.render(f"blue: {blue_wins}", True, (100, 149, 237))
        blue_rect = blue_text.get_rect(center=(64, 65))
        main_display.blit(blue_text, blue_rect)

        # Red score
        red_text = score_font.render(f"red: {red_wins}", True, (255, 99, 71))
        red_rect = red_text.get_rect(center=(64, 90))
        main_display.blit(red_text, red_rect)

