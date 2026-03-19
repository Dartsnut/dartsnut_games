"""Cut animation entity for fruit hit effects."""

import pygame


class CutAnimation:
    """Represents a cut animation that plays when a fruit is hit."""
    
    # Animation frame rate (frames per second)
    FRAME_RATE = 12.0  # 12 fps
    
    def __init__(self, x, y, animation_frames, scale=1.0):
        """Initialize a cut animation.
        
        Args:
            x: X position where animation should play
            y: Y position where animation should play
            animation_frames: List of pygame.Surface objects for animation frames
            scale: Scale factor for the animation frames (default 1.0)
        """
        self.x = x
        self.y = y
        self.scale = scale
        
        # Scale animation frames if needed
        if scale != 1.0:
            import pygame
            self.animation_frames = []
            for frame in animation_frames:
                orig_w, orig_h = frame.get_size()
                new_w = int(orig_w * scale)
                new_h = int(orig_h * scale)
                scaled_frame = pygame.transform.scale(frame, (new_w, new_h))
                self.animation_frames.append(scaled_frame)
        else:
            self.animation_frames = animation_frames
        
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
        """Render the current animation frame.
        
        Args:
            surface: Pygame surface to render on
        """
        if not self.active or not self.animation_frames:
            return
        
        # Get current frame (clamp to valid range)
        frame_index = min(self.current_frame_index, len(self.animation_frames) - 1)
        current_frame = self.animation_frames[frame_index]
        
        if current_frame:
            # Get image rect and center it on animation position
            img_rect = current_frame.get_rect()
            img_rect.center = (int(self.x), int(self.y))
            surface.blit(current_frame, img_rect)
    
    def is_complete(self):
        """Check if animation has finished playing.
        
        Returns:
            bool: True if animation is complete, False otherwise
        """
        return not self.active

