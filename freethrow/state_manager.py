"""State manager for game state management and transitions."""

from states import TitleState, PlayState, WinState
from state_constants import TITLE, PLAY, WIN


class StateManager:
    """Manages game state and state-specific data for Free Throw."""

    def __init__(self, engine=None, sound_manager=None, input_handler=None):
        """Initialize state manager to TITLE state."""
        self.engine = engine
        self.sound_manager = sound_manager
        self.input_handler = input_handler

        # Create state instances
        self.states = {
            TITLE: TitleState(),
            PLAY: PlayState(),
            WIN: WinState(),
        }
        self.current_state_name = TITLE
        self.current_state = self.states[TITLE]

        # Free-throw game state (shared across states)
        self.var_player = 1
        self.var_current_player = 0
        self.var_rounds = [1, 1, 1, 1]
        self.var_winning_player = None
        self.var_scores = [0, 0, 0, 0]

    def get_state(self):
        """Get current game state name."""
        return self.current_state_name

    def set_state(self, new_state_name):
        """Change to a new state."""
        if new_state_name in self.states:
            self.current_state.on_exit()

            if self.current_state_name == TITLE and new_state_name == PLAY:
                self.var_rounds = [1, 1, 1, 1]
                self.var_scores = [0, 0, 0, 0]
                self.var_current_player = 0

            if new_state_name == PLAY and self.engine:
                self.engine.reset_blocking_state()

            self.current_state_name = new_state_name
            self.current_state = self.states[new_state_name]
            self.current_state.on_enter()

    def update(self, button_events, dart_hits=None, active_darts=None, dt=None, arrow_keys=None):
        """Update state-specific logic."""
        self.current_state.update(button_events, dart_hits, active_darts, self, dt, arrow_keys=arrow_keys or [])

    def get_state_data(self):
        """Get state-specific data."""
        return self.current_state.get_data()

    def get_current_state(self):
        """Get current state instance."""
        return self.current_state
