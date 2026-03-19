"""Sprite animation manager for dart hit effects."""

import pygame
from dart_colors import COLOR_RGB, COLORS


class DartHitAnimation:
    """Animation for dart hit effects."""
    
    def __init__(self, x, y, color_name):
        """Initialize dart hit animation.
        
        Args:
            x: X position
            y: Y position
            color_name: Color name (e.g., "red", "yellow", "green", "blue")
        """
        self.x = float(x)
        self.y = float(y)
        self.color_name = color_name
        
        # Map full color names to RGB values
        # get_dart_color returns full names like "red", "yellow", "green", "blue"
        # but COLOR_RGB uses abbreviated keys, so we need to map them
        color_name_to_rgb = {
            "red": COLORS[0],
            "yellow": COLORS[1],
            "green": COLORS[2],
            "blue": COLORS[3],
        }
        # Also support abbreviated names for compatibility
        color_name_to_rgb.update(COLOR_RGB)
        
        self.color_rgb = color_name_to_rgb.get(color_name, (255, 255, 255))
        
        # Animation state
        self.time = 0.0
        self.duration = 0.5  # Animation duration in seconds
        self.is_complete = False
        
    def set_position(self, x, y):
        """Update animation position.
        
        Args:
            x: New X position
            y: New Y position
        """
        self.x = float(x)
        self.y = float(y)
        
    def update(self, dt):
        """Update animation frame.
        
        Args:
            dt: Delta time in seconds
        """
        if self.is_complete:
            return
            
        self.time += dt
        if self.time >= self.duration:
            self.is_complete = True
            self.time = self.duration
            
    def render(self, surface):
        """Render the animation.
        
        Args:
            surface: Pygame surface to render on
        """
        if self.is_complete:
            return
            
        # Calculate animation progress (0.0 to 1.0)
        progress = self.time / self.duration
        
        # Create expanding ring effect
        # Ring expands from 2 to 12 pixels radius
        min_radius = 2
        max_radius = 12
        radius = min_radius + (max_radius - min_radius) * progress
        
        # Alpha fades out as animation progresses
        alpha = int(255 * (1.0 - progress))
        alpha = max(0, min(255, alpha))
        
        # Draw expanding ring
        if alpha > 0:
            # Create a temporary surface for alpha blending
            temp_surface = pygame.Surface((int(radius * 2 + 4), int(radius * 2 + 4)), pygame.SRCALPHA)
            pygame.draw.circle(
                temp_surface,
                (*self.color_rgb, alpha),
                (int(radius + 2), int(radius + 2)),
                int(radius),
                2  # 2 pixel wide ring
            )
            # Blit to main surface at correct position
            blit_x = int(self.x - radius - 2)
            blit_y = int(self.y - radius - 2)
            surface.blit(temp_surface, (blit_x, blit_y))
            
        # Draw center dot
        center_alpha = int(255 * (1.0 - progress * 0.5))
        center_alpha = max(0, min(255, center_alpha))
        if center_alpha > 0:
            pygame.draw.circle(
                surface,
                self.color_rgb,
                (int(self.x), int(self.y)),
                2
            )


class SpriteManager:
    """Manages sprite animations for dart hits."""
    
    def __init__(self, base_dir):
        """Initialize sprite manager.
        
        Args:
            base_dir: Base directory for assets (currently unused but kept for API compatibility)
        """
        self.base_dir = base_dir
        
    def create_animation(self, x, y, color_name):
        """Create a new dart hit animation.
        
        Args:
            x: X position
            y: Y position
            color_name: Color name (e.g., "red", "yellow", "green", "blue")
            
        Returns:
            DartHitAnimation instance
        """
        return DartHitAnimation(x, y, color_name)

