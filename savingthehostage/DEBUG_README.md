# Character Animation Debug Viewer

## Overview
The `debug_character.py` script provides a visual debug tool to view all character animations as they appear in the game. It displays all 12 character variants (0-11) with their Death, Hurt, and Idle animations in a grid layout.

## Features
- **Grid View**: Shows all characters in a 4x3 grid with their animation frames
- **Detailed View**: Large preview of the currently selected character
- **Animation Control**: Navigate through different characters and animation types
- **Real-time Animation**: See animations play at the same speed as in the game
- **Frame Information**: Display current frame number and total frames

## Controls
- **← →** : Select Character (0-11)
- **↑ ↓** : Select Animation Type (Idle, Hurt, Death)
- **SPACE** : Pause/Resume Animation
- **ESC** : Exit

## Usage
```bash
python debug_character.py
```

## Character Data
The script loads character animations from the `Game Art` folder:
- **Idle Animation**: Character standing/walking frames
- **Hurt Animation**: Character taking damage frames  
- **Death Animation**: Character dying frames

Each character has different numbers of frames:
- Most characters: 4 idle, 2 hurt, 6 death frames
- Character 5: 4 idle, 2 hurt, 4 death frames (Boss character)
- Character 7: 6 idle, 2 hurt, 6 death frames (Extended idle animation)

## Technical Details
- Uses the same sprite slicing logic as the main game
- Animation speed matches the game (6 frames per animation frame)
- Displays sprites at original game resolution (48x48 pixels)
- Grid layout shows first 3 frames of each animation type
- Detailed view shows full-size animated sprite

## Requirements
- Python 3.x
- Pygame
- All character assets in `Game Art` folder must be present
