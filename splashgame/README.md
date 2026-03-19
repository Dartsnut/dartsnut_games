# Splash Game - Pygame Version

A pygame-based implementation of the splash painting game, restructured for better organization and maintainability.

## Features

- **Proper pygame architecture**: Clean separation of concerns with dedicated classes for game logic, rendering, and state management
- **Event-driven design**: Proper pygame event handling for keyboard input
- **Configurable settings**: All game constants moved to a separate config file
- **Resource management**: Proper initialization and cleanup of pygame resources
- **Backwards compatibility**: Maintains the original API for existing code

## Architecture

### Classes

- **`SplashGame`**: Main game class that orchestrates the entire application
- **`SplashModel`**: Pure game state management (no pygame dependencies)
- **`SplashRenderer`**: Handles all visual rendering using pygame
- **`GameState`**: Enum for managing game states (START, PLAYING, PAUSED)

### Key Improvements

1. **Proper pygame initialization**: Uses `pygame.init()` and proper cleanup
2. **Event handling**: Dedicated `handle_events()` method for pygame events
3. **Game loop**: Standard pygame game loop with clock-based frame limiting
4. **Resource management**: Proper screen, clock, and font management
5. **Configuration**: All settings moved to `config.py`
6. **Error handling**: Proper exception handling and cleanup

## Controls

- **1**: Reset game
- **2**: Start game
- **3**: Pause game
- **ESC**: Quit game

## Running the Game

```bash
python main.py
```

## Dependencies

- pygame
- numpy
- PIL (Pillow) - for image processing if scoreboard.png exists

## Configuration

Game settings can be modified in `config.py`:
- Display dimensions
- Colors
- FPS target
- Control mappings
- Splash grid patterns

## Backwards Compatibility

The restructured game maintains compatibility with the original API:
- `game.start()` - starts the game
- `game.Start()` - alternative method name
- All original functionality preserved
