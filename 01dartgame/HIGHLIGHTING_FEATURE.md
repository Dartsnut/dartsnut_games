# Dartboard Sector Highlighting Feature

## Overview

The DartGame now includes a sector highlighting feature that allows you to visually highlight specific sectors on the dartboard with a bright yellow overlay. This feature is useful for:

- Indicating target areas for players
- Showing where darts have landed
- Visual feedback during gameplay
- Training and practice modes

## How It Works

### Core Functionality

The highlighting system works by:

1. **Sector Identification**: Each pixel on the dartboard belongs to a specific sector
2. **Color Blending**: When a sector is highlighted, its original color is blended with a bright yellow overlay
3. **Dynamic Redrawing**: The dartboard surface is redrawn with the highlight applied

### Key Methods

#### `highlight_sector(sector_index)`
Highlights a specific sector on the dartboard.

```python
dartboard = Dartboard()
dartboard.highlight_sector(0)  # Highlight double bull
dartboard.highlight_sector(1)  # Highlight single bull
dartboard.highlight_sector(82) # Highlight sector 20 inner single
```

#### `clear_highlight()`
Removes the current highlight from the dartboard.

```python
dartboard.clear_highlight()
```

#### `get_sector_index(x, y)`
Gets the sector index for a given pixel position.

```python
sector_index = dartboard.get_sector_index(x, y)
if sector_index >= 0:
    dartboard.highlight_sector(sector_index)
```

## Sector Index Mapping

The dartboard has the following sector structure:

- **Sector 0**: Double Bull (50 points)
- **Sector 1**: Single Bull (25 points)
- **Sectors 2-81**: Main dartboard sectors

Each main sector (1-20) is divided into 4 parts:
- Inner Single (2 + sector_number * 4)
- Triple Ring (2 + sector_number * 4 + 1)
- Outer Single (2 + sector_number * 4 + 2)
- Double Ring (2 + sector_number * 4 + 3)

### Example Sector Indices

| Sector | Inner Single | Triple Ring | Outer Single | Double Ring |
|--------|--------------|-------------|--------------|-------------|
| 1      | 2            | 3           | 4            | 5           |
| 5      | 22           | 23          | 24           | 25          |
| 10     | 42           | 43          | 44           | 45          |
| 20     | 82           | 83          | 84           | 85          |

## Integration with Game

The highlighting feature is automatically integrated into the main game:

1. **Hit Detection**: When a dart hits the board, the corresponding sector is highlighted
2. **Player Switching**: Highlights are cleared when switching between players
3. **Game Reset**: Highlights are cleared when resetting the game

### Code Example

```python
# In the game's handle_dart_hits method
x, y = hits[0][0], hits[0][1]
score = self.dartboard.get_score(x, y)

# Highlight the sector that was hit
sector_index = self.dartboard.get_sector_index(x, y)
if sector_index >= 0:
    self.dartboard.highlight_sector(sector_index)
```

## Demo Scripts

### Basic Test (`test_highlight.py`)
A simple test script that demonstrates the highlighting functionality with keyboard controls.

### Full Demonstration (`demo_highlight.py`)
A comprehensive demonstration showing different sectors and their highlighting effects.

### Running the Demos

```bash
# From the DartGame directory
python test_highlight.py
python demo_highlight.py
```

## Visual Effect

When a sector is highlighted:
- The original sector color is preserved
- A bright yellow overlay (RGB: 255, 255, 0) with 50% alpha is applied
- The colors are blended using alpha blending
- The effect is immediately visible on the dartboard

## Technical Details

### Color Blending Algorithm

```python
def _blend_colors(self, color1, color2):
    """Blend two colors with alpha blending"""
    if len(color1) == 3:
        color1 = (*color1, 255)
    if len(color2) == 3:
        color2 = (*color2, 255)
    
    alpha = color2[3] / 255.0
    blended = []
    for i in range(3):
        blended.append(int(color1[i] * (1 - alpha) + color2[i] * alpha))
    
    return tuple(blended)
```

### Performance Considerations

- The highlighting system redraws the entire dartboard surface
- This is efficient for the small 128x128 dartboard
- Highlights are applied immediately without animation delays
- The system is designed to work with the existing game loop

## Future Enhancements

Potential improvements to the highlighting system:

1. **Multiple Highlights**: Support for highlighting multiple sectors simultaneously
2. **Animation**: Smooth fade-in/fade-out effects for highlights
3. **Custom Colors**: Allow different highlight colors for different purposes
4. **Persistence**: Keep highlights visible for a specified duration
5. **Pattern Highlighting**: Highlight specific patterns or combinations

## Usage Examples

### Training Mode
```python
# Highlight a target sector for practice
target_sector = 82  # Sector 20 inner single
dartboard.highlight_sector(target_sector)
```

### Hit Feedback
```python
# Show where the last dart landed
hit_x, hit_y = get_dart_position()
sector = dartboard.get_sector_index(hit_x, hit_y)
dartboard.highlight_sector(sector)
```

### Strategy Display
```python
# Highlight recommended targets
for sector in recommended_targets:
    dartboard.highlight_sector(sector)
```
