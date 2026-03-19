# Space Fighter

A simple 2D space shooter game implemented in Python using Pygame.

## Game Description

Space Fighter is a vertical shooter game where you control a mark (player) and shoot bullets to defeat bosses. The game features 12 levels with increasing difficulty, entrance animations, and level transitions.

## Project Structure

The project has been organized into multiple modules for better maintainability:

- `main.py`: Entry point for the game
- `constants.py`: Game constants, colors, and level configurations
- `entities.py`: Game entities (Boss, Mark, Bullet)
- `animations.py`: Functions for loading animation frames
- `game.py`: Main game class that handles the game loop and state management

## Controls

- **Mouse Movement**: Move the cursor to aim
- **Left Mouse Button**: Shoot bullets
- **Escape Key**: Exit the game
- **Any Key/Click**: Skip animations

## Asset Requirements

The game requires the following assets to be placed in the appropriate directories:

- `assets/opening/op{1-19}.png`: Opening animation frames
- `assets/open_loop/start{1-3}.png`: Opening loop animation frames
- `assets/entering/start{3-13}.png`: Entering animation frames
- `assets/level/levelshow{1-3}.png`: Level intro animation frames
- `assets/level/level{1-12}{a-b}.png`: Level-specific animation frames for all 12 levels
- `assets/bosses/boss{1-12}.png`: Boss images for each level
- `assets/bullet/hit/{color}{1-5}.png`: Bullet hit animations (where color is blu/gre/red/yel)
- `assets/bullet/miss/{color}{1-3}.png`: Bullet miss animations (where color is blu/gre/red/yel)

The game will create these directories if they don't exist and will handle missing files gracefully. If a boss image is not found, a circular outline will be displayed instead.

## Running the Game

```bash
python main.py
```

## Game Features

- 12 levels with increasing difficulty
- Unique boss images for each level
- Invisible bullets with hit and miss animations
- Boss enemies with health bars
- Entrance animations for the player character
- Level transition animations
- Game over and win conditions 