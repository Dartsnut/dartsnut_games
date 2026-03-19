# Animation configuration settings
# This file centralizes all animation timing and speed settings

# General animation speeds
OPENING_FRAME_DURATION = 100  # Duration of each frame in opening animation (ms)

# Mark animation settings
MARK_ANIMATION_SPEED = 100  # Duration of each frame in mark appearing/disappearing (ms)
MARK_TOTAL_FRAMES = 4  # Number of frames for mark animations

# Bullet animation settings
BULLET_ANIMATION_SPEED = (
    100  # Time between bullet animation frames (ms) - 200ms total for 5 frames
)

# Boss animation settings
BOSS_ENTRANCE_SPEED = 2  # Speed of boss entrance movement (pixels per frame)
BOSS_EXIT_SPEED = 2  # Speed of boss exit movement (pixels per frame)
BOSS_HP_ANIMATION_SPEED = 0.5  # HP increase per frame during entrance
BOSS_HP_DECREASE_SPEED = 0.3  # HP decrease per frame after taking damage
