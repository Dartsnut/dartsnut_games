"""Countdown state implementation."""

from states.base_state import BaseState
from state_constants import QUESTION


class CountDownState(BaseState):
    """Countdown state - 3 second countdown before question."""

    def __init__(self):
        """Initialize countdown state."""
        super().__init__()
        self.countdown_started = False
        self.countdown_timer = 0.0

    def on_enter(self):
        """Reset countdown when entering this state."""
        self.countdown_started = False
        self.countdown_timer = 0.0

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update countdown state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0  # Default to 60 FPS if dt not provided

        # Auto-start countdown when entering state
        if not self.countdown_started:
            self.countdown_started = True
            self.countdown_timer = 0.0

        # Update countdown timer
        if self.countdown_started:
            self.countdown_timer += dt

            # Check if countdown has reached 3 seconds
            if self.countdown_timer >= 3.0:
                # Transition to QUESTION state
                if state_manager:
                    state_manager.set_state(QUESTION)

    def render(self, main_display, secondary_display, get_font):
        """Render countdown state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        if self.countdown_started:
            # Display countdown number (3, 2, 1)
            if self.countdown_timer < 3.0:
                # Calculate current countdown value (3 -> 2 -> 1)
                countdown_value = 3 - int(self.countdown_timer)
                if countdown_value > 0:
                    # Use large font for countdown number
                    font = get_font(48)
                    text = font.render(str(countdown_value), False, (255, 255, 255))
                    text_rect = text.get_rect(center=(64, 64))
                    main_display.blit(text, text_rect)
                else:
                    # Show "go!" or blank
                    font = get_font(24)
                    text = font.render("go!", False, (0, 255, 0))
                    text_rect = text.get_rect(center=(64, 64))
                    main_display.blit(text, text_rect)

