"""Bomb explosion animation entity for bomb hit effects."""

import pygame


class BombExplosionAnimation:
    """Represents a bomb explosion animation that plays when a bomb is hit."""
    
    # Animation frame rate (frames per second)
    FRAME_RATE = 24.0  # 24 fps (double speed)
    
    def __init__(self, animation_frames, screen_width=128, screen_height=128):
        """Initialize a bomb explosion animation.
        
        Args:
            animation_frames: List of pygame.Surface objects for animation frames
            screen_width: Width of the screen to fill (default 128)
            screen_height: Height of the screen to fill (default 128)
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        
        # Scale animation frames to full screen
        self.animation_frames = []
        for frame in animation_frames:
            # Scale each frame to fill the entire screen
            scaled_frame = pygame.transform.scale(frame, (screen_width, screen_height))
            self.animation_frames.append(scaled_frame)
        
        self.current_frame_index = 0
        self.frame_timer = 0.0
        self.frame_duration = 1.0 / self.FRAME_RATE  # Duration of each frame in seconds
        self.active = True
        
    def update(self, dt):
        """Update animation frame based on delta time.
        
        Args:
            dt: Delta time in seconds
        """
        if not self.active:
            return
        
        self.frame_timer += dt
        
        # Advance to next frame if enough time has passed
        if self.frame_timer >= self.frame_duration:
            self.frame_timer = 0.0
            self.current_frame_index += 1
            
            # Check if animation is complete
            if self.current_frame_index >= len(self.animation_frames):
                self.active = False
    
    def render(self, surface):
        """Render the current animation frame full screen.
        
        Args:
            surface: Pygame surface to render on
        """
        if not self.active or not self.animation_frames:
            return
        
        # Get current frame (clamp to valid range)
        frame_index = min(self.current_frame_index, len(self.animation_frames) - 1)
        current_frame = self.animation_frames[frame_index]
        
        if current_frame:
            # Blit full screen (frame is already scaled to screen size)
            surface.blit(current_frame, (0, 0))
    
    def is_complete(self):
        """Check if animation has finished playing.
        
        Returns:
            bool: True if animation is complete, False otherwise
        """
        return not self.active

