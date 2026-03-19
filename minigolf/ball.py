"""Ball class for managing ball state and animations."""

import pygame
import config


class Ball:
    """Manages ball position, state, and animations."""
    
    def __init__(self, start_pos):
        """Initialize the ball.
        
        Args:
            start_pos: [x, y] starting pixel position
        """
        self.position = [start_pos[0], start_pos[1]]
        
        # Animation states
        self.is_animating = False
        self.is_blinking = False
        self.is_fading = False
        self.is_in_sand = False
        
        # Movement animation
        self.anim_start_pos = [start_pos[0], start_pos[1]]
        self.anim_end_pos = [start_pos[0], start_pos[1]]
        self.anim_start_ms = 0
        
        # Blink animation
        self.blink_start_ms = 0
        self.blink_target_pos = [start_pos[0], start_pos[1]]
        
        # Fade animation
        self.ball_fade_start_ms = 0
    
    def reset(self, start_pos):
        """Reset ball to start position.
        
        Args:
            start_pos: [x, y] starting pixel position
        """
        self.position = [start_pos[0], start_pos[1]]
        self.is_animating = False
        self.is_blinking = False
        self.is_fading = False
        self.is_in_sand = False
        self.anim_start_pos = [start_pos[0], start_pos[1]]
        self.anim_end_pos = [start_pos[0], start_pos[1]]
        self.anim_start_ms = 0
        self.blink_start_ms = 0
        self.blink_target_pos = [start_pos[0], start_pos[1]]
        self.ball_fade_start_ms = 0
    
    def start_animation(self, target_pos, start_time_ms):
        """Start movement animation to target position.
        
        Args:
            target_pos: [x, y] target pixel position
            start_time_ms: Current time in milliseconds
        """
        self.anim_start_pos = [int(self.position[0]), int(self.position[1])]
        self.anim_end_pos = [int(target_pos[0]), int(target_pos[1])]
        self.anim_start_ms = start_time_ms
        self.is_animating = True
    
    def start_blink(self, target_pos, start_time_ms):
        """Start blink animation to move to safe position.
        
        Args:
            target_pos: [x, y] target pixel position
            start_time_ms: Current time in milliseconds
        """
        self.blink_target_pos = [target_pos[0], target_pos[1]]
        self.blink_start_ms = start_time_ms
        self.is_blinking = True
    
    def start_fade(self, start_time_ms):
        """Start fade animation before win state.
        
        Args:
            start_time_ms: Current time in milliseconds
        """
        self.ball_fade_start_ms = start_time_ms
        self.is_fading = True
        self.is_animating = False
        self.is_blinking = False
    
    def update_animation(self, current_time_ms):
        """Update movement animation (ease-out cubic).
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            bool: True if animation completed, False otherwise
        """
        if not self.is_animating:
            return False
        
        t = max(0.0, min(1.0, (current_time_ms - self.anim_start_ms) / config.ANIM_DURATION_MS))
        eased = 1.0 - (1.0 - t) ** 3
        
        self.position[0] = int(
            self.anim_start_pos[0] + (self.anim_end_pos[0] - self.anim_start_pos[0]) * eased
        )
        self.position[1] = int(
            self.anim_start_pos[1] + (self.anim_end_pos[1] - self.anim_start_pos[1]) * eased
        )
        
        if t >= 1.0:
            self.position = [self.anim_end_pos[0], self.anim_end_pos[1]]
            self.is_animating = False
            return True
        
        return False
    
    def update_blink(self, current_time_ms):
        """Update blink animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            bool: True if blink completed, False otherwise
        """
        if not self.is_blinking:
            return False
        
        elapsed = current_time_ms - self.blink_start_ms
        if elapsed >= config.BLINK_DURATION_MS:
            self.position = [self.blink_target_pos[0], self.blink_target_pos[1]]
            self.is_blinking = False
            return True
        
        return False
    
    def update_fade(self, current_time_ms):
        """Update fade animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            bool: True if fade completed, False otherwise
        """
        if not self.is_fading:
            return False
        
        elapsed_ms = current_time_ms - self.ball_fade_start_ms
        if elapsed_ms >= config.BALL_FADE_DURATION_MS:
            self.is_fading = False
            return True
        
        return False
    
    def get_fade_alpha(self, current_time_ms):
        """Get current alpha value for fade animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            int: Alpha value (0-255)
        """
        if not self.is_fading:
            return 255
        
        elapsed_ms = current_time_ms - self.ball_fade_start_ms
        alpha = int(255 * (1.0 - min(1.0, elapsed_ms / config.BALL_FADE_DURATION_MS)))
        return alpha
    
    def should_show_ball(self, current_time_ms):
        """Check if ball should be visible during blink animation.
        
        Args:
            current_time_ms: Current time in milliseconds
            
        Returns:
            bool: True if ball should be visible
        """
        if not self.is_blinking:
            return True
        
        elapsed = current_time_ms - self.blink_start_ms
        # Blink every 150ms (toggle visibility)
        return (elapsed // 150) % 2 == 0

