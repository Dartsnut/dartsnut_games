# Retro Effect Feature

## Overview
The DartGame now includes a retro-style visual effect that triggers when a dart hits the board. This effect creates an immersive, arcade-like experience with multiple visual layers.

## Features

### 1. Flash Effect
- A bright white flash that appears immediately when a dart hits
- Gradually fades out over the duration of the effect
- Creates an instant visual feedback for successful hits

### 2. Particle System
- 30 colorful particles spawn across the entire board
- Particles have random colors: Yellow, Magenta, Cyan, White, Red, Green, Orange, Purple
- Each particle has:
  - Random velocity and direction
  - Variable size (2-4 pixels)
  - Life span that determines fade-out
  - Bounce physics off screen edges

### 3. Scanline Effect
- Retro CRT-style scanlines that sweep across the screen
- Creates an authentic vintage arcade feel
- Intensity decreases over time

### 4. CRT Distortion
- Subtle vertical distortion lines that move across the screen
- Simulates old CRT monitor artifacts
- Adds to the retro aesthetic

### 5. Ripple Effect
- A circular ripple that expands from the center of the board
- White ring that grows outward and fades
- Creates a "shockwave" effect from the impact

## Technical Implementation

### Triggering
The effect is triggered in `game.py` when a dart hit is detected:
```python
# Trigger retro effect when dart hits
self.dartboard.trigger_retro_effect()
```

### Duration
- Total effect duration: 45 frames (0.75 seconds at 60fps)
- Flash effect: Fades over first 25 frames
- Particles: Live for 25-50 frames each
- Ripple: Expands for 50 frames

### Performance
- Optimized for the 128x128 pixel display
- Uses alpha blending for smooth transitions
- Minimal impact on game performance

## Visual Impact
The retro effect creates a satisfying visual reward for successful dart throws, enhancing the game's arcade feel and providing immediate feedback to players. The combination of multiple effects creates a rich, layered visual experience that makes each hit feel impactful and exciting.

## Customization
The effect can be easily customized by modifying:
- `retro_effect_duration`: Change how long the effect lasts
- Particle count, colors, and physics
- Flash intensity and fade rate
- Ripple expansion speed
- Scanline and distortion parameters

