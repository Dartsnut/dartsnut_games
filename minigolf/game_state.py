"""Game state management."""

from enum import Enum


class GameState(Enum):
    """Enumeration of game states."""
    OPENING = "opening"
    SELECT_COURSE = "select_course"
    NORMAL = "normal"
    PUTTING_AREA = "putting_area"
    WIN = "win"
    SUMMARY = "summary"


class GameStateManager:
    """Manages game state transitions."""
    
    def __init__(self, initial_state=GameState.NORMAL):
        """Initialize the state manager.
        
        Args:
            initial_state: Initial game state
        """
        self.current_state = initial_state
    
    def transition_to(self, new_state):
        """Transition to a new game state.
        
        Args:
            new_state: GameState enum value
        """
        self.current_state = new_state
    
    def is_state(self, state):
        """Check if current state matches given state.
        
        Args:
            state: GameState enum value to check
            
        Returns:
            bool: True if states match
        """
        return self.current_state == state
    
    def is_in_gameplay(self):
        """Check if game is in a gameplay state (not opening, select, or win).

        Returns:
            bool: True if in normal or putting_area state
        """
        return self.current_state in (GameState.NORMAL, GameState.PUTTING_AREA)

