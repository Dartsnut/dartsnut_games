"""State manager for game state management and transitions."""

from states import TitleState, PlayState, WinState, SummaryState
from state_constants import TITLE, PLAY, WIN, SUMMARY


class StateManager:
    """Manages game state and state-specific data."""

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
            SUMMARY: SummaryState(),
        }
        self.current_state_name = TITLE
        self.current_state = self.states[TITLE]
        self.current_level = 1
        self.max_level = 9
        
        # Track level wins per player (by color name)
        self.player_wins = {}
        
        # Players list (auto-registered during gameplay)
        self.players = []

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
            
            # Reset level and wins when transitioning from TITLE to PLAY
            if self.current_state_name == TITLE and new_state_name == PLAY:
                self.current_level = 1
                self.player_wins = {}
                # Start with 0 players - they will auto-register on first dart hit
                self.players = []
            
            # Reset blocking state when entering PLAY state
            if new_state_name == PLAY and self.engine:
                self.engine.reset_blocking_state()
            
            # Update current state
            self.current_state_name = new_state_name
            self.current_state = self.states[new_state_name]
            
            # Call on_enter for new state
            self.current_state.on_enter()

    def update(self, button_events, dart_hits=None, active_darts=None, dt=None):
        """Update state-specific logic.
        
        Args:
            button_events: Dictionary of button release events
            dart_hits: List of tuples (dart_index, x, y) for new dart hits
            active_darts: List of tuples (dart_index, x, y) for all active darts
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

    def record_level_win(self, player):
        """Record a level win for a player.
        
        Args:
            player: Player object that won the level
        """
        color_name = player.color_name
        if color_name not in self.player_wins:
            self.player_wins[color_name] = 0
        self.player_wins[color_name] += 1
        player.level_wins += 1

    def get_player_wins(self):
        """Get level win counts for all players.
        
        Returns:
            dict: Dictionary mapping color names to win counts
        """
        return self.player_wins.copy()
    
    def set_players(self, players):
        """Set the players list.
        
        Args:
            players: List of Player objects
        """
        self.players = players
        # Initialize player_wins dict
        for player in players:
            if player.color_name not in self.player_wins:
                self.player_wins[player.color_name] = 0
    
    def get_players(self):
        """Get the players list.
        
        Returns:
            list: List of Player objects
        """
        return self.players
