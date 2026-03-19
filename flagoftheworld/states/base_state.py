"""Base state class for game states."""

from abc import ABC, abstractmethod


class BaseState(ABC):
    """Abstract base class for all game states."""

    def __init__(self):
        """Initialize the state."""
        self.data = {}

    @abstractmethod
    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update state-specific logic.

        Args:
            button_events: Dictionary of button release events
            dart_hits: List of tuples (dart_index, x, y) for new dart hits
            active_darts: List of tuples (dart_index, x, y) for all active darts
            state_manager: Reference to StateManager for state transitions
            dt: Delta time in seconds since last frame
        """
        pass

    @abstractmethod
    def render(self, main_display, secondary_display, get_font):
        """Render the state.

        Args:
            main_display: Main display surface (128x128)
            secondary_display: Secondary display surface (64x32)
            get_font: Function to get font by size
        """
        pass

    def on_enter(self):
        """Called when entering this state. Override for initialization."""
        pass

    def on_exit(self):
        """Called when exiting this state. Override for cleanup."""
        pass

    def get_data(self):
        """Get state-specific data.

        Returns:
            dict: State-specific data dictionary
        """
        return self.data

