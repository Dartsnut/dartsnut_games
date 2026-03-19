# Turn-End Effects System

## Overview

The turn-end effects system adds visual feedback when players meet specific rules at the end of their turn. These effects are displayed right after turn completion and before the player switch animation, lasting for exactly 1 second each.

## Architecture

### Core Components

1. **TurnEffectType Enum** - Defines different types of effects
2. **TurnEffectData Dataclass** - Stores effect information and timing
3. **TurnEffectsManager Class** - Manages effect lifecycle and cleanup
4. **GameState Integration** - Detects and triggers effects based on game rules
5. **StateRenderer Integration** - Renders animated effects on screen

### Effect Types

| Effect Type | Trigger Condition | Visual Style | Color |
|-------------|------------------|--------------|-------|
| **Hat Trick** | 3 bulls (3x25 or 3x50, but not 150 or 180 total) | Golden sparkles with pulsing glow | Gold (255, 215, 0) |
| **Ton** | Exactly 180 points | Expanding magenta rings with bounce | Magenta (255, 0, 255) |
| **High Ton** | 150-179 points | Expanding green rings with bounce | Green (0, 255, 0) |
| **Low Ton** | 100-149 points | Expanding orange rings | Orange (255, 165, 0) |
| **Bust** | Player goes bust (negative score) | Pulsing red background with shake | Red (255, 0, 0) |
| **Close Call** | Score ≤ 20 points remaining | Flashing orange border | Orange (255, 165, 0) |

## Implementation Details

### Effect Detection Logic

Effects are detected in two places:

1. **During Shot Processing** (`_process_standard_shot`):
   - Bust effects are triggered immediately when a shot would cause a negative score

2. **At Turn End** (`_check_turn_end_effects`):
   - Hat Trick, Ton, High Ton, Low Ton, and Close Call effects are checked after all 3 darts are thrown

### Timing and Lifecycle

- Effects are triggered when a player completes their turn (3 darts thrown)
- Each effect lasts exactly 1 second (60 frames at 60 FPS)
- Effects are cleared when the player presses A to switch turns
- Multiple effects can be active simultaneously
- Effects automatically expire and are cleaned up

### Rendering System

The `StateRenderer` includes specialized rendering methods for each effect type:

- **Hat Trick**: Golden glow with rotating sparkles
- **Ton**: Expanding magenta rings with bouncing text
- **High Ton**: Expanding green rings with bouncing text
- **Low Ton**: Expanding orange rings
- **Bust**: Pulsing red background with shaking text
- **Close Call**: Flashing border with text

All effects use smooth animations with progress-based timing and alpha blending.

## Usage

The system is automatically integrated into the game flow:

1. Player throws 3 darts
2. System checks for applicable effects
3. Effects are displayed for 1 second
4. Player presses A to continue
5. Effects are cleared and player switches

## Future Extensions

The system is designed to be easily extensible:

1. **Add New Effect Types**: Add to `TurnEffectType` enum
2. **Add Detection Logic**: Extend `_check_turn_end_effects` method
3. **Add Rendering**: Create new `_render_*_effect` method in `StateRenderer`
4. **Customize Timing**: Modify duration in `TurnEffectData` or add per-effect timing

## Files Modified

- `game_state.py`: Added effect types, data structures, and detection logic
- `state_renderer.py`: Added effect rendering methods
- `game.py`: Added effect cleanup on player switch

## Testing

The system has been tested with various scenarios:
- Hat trick turns (3x25 or 3x50, but not 150 or 180 total)
- Ton turns (exactly 180 points)
- High ton turns (150-179 points)
- Low ton turns (100-149 points)
- Bust scenarios (negative score)
- Close call scenarios (≤20 points remaining)

All effects trigger correctly and display appropriate visual feedback.

## Effect Priority

Effects are checked in the following order to ensure proper prioritization:
1. **Ton** (180 points) - highest priority
2. **Hat Trick** (3 bulls, but not 150 or 180 total)
3. **High Ton** (150-179 points)
4. **Low Ton** (100-149 points)

This ensures that more specific achievements (like Ton) take precedence over general patterns (like Hat Trick).
