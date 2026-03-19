# DartGame State Management System

## Overview

The DartGame has been refactored to use a clean, state-based architecture that separates game logic from rendering and input handling. This makes the code more maintainable, testable, and easier to extend.

## Architecture

### Core Components

1. **GameState** (`game_state.py`) - Central state manager
2. **StateRenderer** (`state_renderer.py`) - Visual representation of states
3. **DartGame** (`game.py`) - Main game controller (refactored)
4. **Game Modes** (`game_modes.py`) - Game rule implementations

### State Machine

The game uses a state machine pattern with the following states:

- **STARTUP** - Initial red screen shown before game starts
- **MENU** - Game menu (not currently implemented)
- **PLAYING** - Active gameplay
- **PLAYER_SWITCH** - Transition between players
- **GAME_OVER** - Game completed
- **PAUSED** - Game paused (not currently implemented)

## Key Benefits

### 1. Separation of Concerns
- **Game Logic**: Handled by `GameState` class
- **Rendering**: Handled by `StateRenderer` class
- **Input**: Handled by `pydartsnut.Dartsnut` (engine)
- **Game Flow**: Orchestrated by `DartGame` class

### 2. Cleaner Code Structure
- Removed scattered state variables from main game class
- Centralized game logic in dedicated state manager
- Clear state transitions with proper initialization

### 3. Better Maintainability
- Easy to add new game states
- Simple to modify game rules
- Clear data flow between components

### 4. Enhanced Testability
- State logic can be tested independently
- Game rules are isolated from rendering
- Input handling is separated from game logic

## Usage Examples

### Adding a New State

```python
# In game_state.py
class GameStateEnum(Enum):
    MENU = "menu"
    PLAYING = "playing"
    NEW_STATE = "new_state"  # Add new state

# Add state-specific logic
def _on_enter_new_state(self):
    # Handle entering new state
    pass
```

### Modifying Game Rules

```python
# In game_state.py
def _process_standard_shot(self, score: int) -> None:
    # Modify scoring logic here
    player = self.players[self.current_player]
    # Custom scoring implementation
```

### Adding Visual Effects

```python
# In state_renderer.py
def _render_new_state(self, game_info: Dict[str, Any]) -> None:
    # Add custom rendering for new state
    pass
```

## State Transitions

### Automatic Transitions
- **PLAYING → GAME_OVER**: When win condition is met
- **PLAYER_SWITCH → PLAYING**: After player switch animation

### Manual Transitions
- **STARTUP → PLAYING**: When any button is pressed
- **PLAYING → PLAYER_SWITCH**: When A button is pressed
- **Any → STARTUP**: When game is reset or mode is switched

### Button Behavior by State
- **STARTUP State**:
  - A button: Starts the game
  - B button: Switches game mode (501 ↔ Cricket)
  - C button: No effect (ignored)
- **PLAYING State**:
  - A button: Switches player
  - B button: Resets game (returns to startup)
  - C button: No effect (game mode switching disabled)
- **Other States**: Button behavior follows playing state rules

## Data Flow

1. **Input** → `engine.get_button_events()` / `engine.get_dart_hits()`
2. **Game Logic** → `GameState.process_shot()` / `switch_player()`
3. **State Update** → `GameState.change_state()`
4. **Rendering** → `StateRenderer.render_state()`
5. **Display** → `pygame.display.flip()`

## Future Enhancements

- **Menu System**: Implement proper menu state with navigation
- **Pause Functionality**: Add pause state with resume capability
- **Settings State**: Configuration and options menu
- **Statistics State**: Game history and player stats
- **Tutorial State**: Help and instructions for new players

## Migration Notes

The refactoring maintains backward compatibility while improving the architecture:

- All existing game modes (501, Cricket) work unchanged
- Input handling remains the same
- Visual effects (retro effects, highlighting) are preserved
- Scoreboard functionality is maintained

## Testing

The new architecture makes it easier to test individual components:

```python
# Test state transitions
game_state = GameState()
game_state.change_state(GameStateEnum.PLAYING)
assert game_state.current_state == GameStateEnum.PLAYING

# Test game logic
game_state.process_shot(50, 64, 64)
assert len(game_state.get_current_player_data().shots) == 1
```
