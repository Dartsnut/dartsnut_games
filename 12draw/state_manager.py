"""State manager for game state management and transitions."""

from states import TitleState, RegisterState, CountDownState, DrawState, SettleState, SummaryState
from state_constants import TITLE, REGISTER, COUNT_DOWN, DRAW, SETTLE, SUMMARY


class StateManager:
    """Manages game state and state-specific data."""

    def __init__(self, engine=None, sound_manager=None):
        """Initialize state manager to TITLE state."""
        self.engine = engine
        self.sound_manager = sound_manager
        
        # Create state instances (pass sound_manager to states that need it)
        self.states = {
            TITLE: TitleState(),
            REGISTER: RegisterState(engine, sound_manager),
            COUNT_DOWN: CountDownState(),
            DRAW: DrawState(sound_manager),
            SETTLE: SettleState(),
            SUMMARY: SummaryState(),
        }
        self.current_state_name = TITLE
        self.current_state = self.states[TITLE]
        self.current_level = 1
        self.max_level = 9
        
        # Track wins per player
        self.player_wins = {"blu": 0, "red": 0}
        
        # Play title BGM on startup
        self._update_bgm(TITLE)

    def _update_bgm(self, state_name):
        """Update BGM based on current state."""
        if self.sound_manager:
            if state_name == TITLE:
                self.sound_manager.play_bgm("title")
            else:
                self.sound_manager.play_bgm("playing")

    def get_state(self):
        """Get current game state name.
        
        Returns:
            str: Current state name
        """
        return self.current_state_name

    def set_state(self, new_state_name):
        """Change to a new state.
        
        Args:
            new_state_name: New state name to transition to
        """
        if new_state_name in self.states:
            # Call on_exit for current state
            self.current_state.on_exit()
            
            # Reset level and wins when transitioning from TITLE to REGISTER
            if self.current_state_name == TITLE and new_state_name == REGISTER:
                self.current_level = 1
                self.player_wins = {"blu": 0, "red": 0}
            
            # Reset blocking state when entering REGISTER state (so darts can be detected for registration)
            if new_state_name == REGISTER and self.engine:
                self.engine.reset_blocking_state()
            
            # Update current state
            self.current_state_name = new_state_name
            self.current_state = self.states[new_state_name]
            
            # Update BGM based on new state
            self._update_bgm(new_state_name)
            
            # Call on_enter for new state
            self.current_state.on_enter()

    def update(self, button_events, dart_hits=None, active_darts=None, dt=None):
        """Update state-specific logic.
        
        Args:
            button_events: Dictionary of button release events
            dart_hits: List of tuples (dart_index, x, y) for new dart hits (for future use)
            active_darts: List of tuples (dart_index, x, y) for all active darts (for register state)
            dt: Delta time in seconds since last frame
        """
        self.current_state.update(button_events, dart_hits, active_darts, self, dt)

    def get_state_data(self):
        """Get state-specific data.
        
        Returns:
            dict: State-specific data dictionary
        """
        return self.current_state.get_data()
    
    def get_current_state(self):
        """Get current state instance.
        
        Returns:
            BaseState: Current state instance
        """
        return self.current_state
    
    def get_current_level(self):
        """Get current level.
        
        Returns:
            int: Current level (1-9)
        """
        return self.current_level
    
    def advance_level(self):
        """Advance to next level.
        
        Returns:
            bool: True if level advanced, False if already at max level
        """
        if self.current_level < self.max_level:
            self.current_level += 1
            return True
        return False

    def record_win(self, color_name):
        """Record a win for a player.
        
        Args:
            color_name: Color name of the winner (e.g., "blu", "red")
        """
        if color_name in self.player_wins:
            self.player_wins[color_name] += 1

    def get_player_wins(self):
        """Get win counts for all players.
        
        Returns:
            dict: Dictionary mapping color names to win counts
        """
        return self.player_wins.copy()
