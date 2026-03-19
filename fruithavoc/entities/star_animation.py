"""Star animation entity for fruit hit effects on secondary display."""

import pygame


class StarAnimation:
    """Represents a star that animates from left to right on secondary display."""
    
    # Speed of star movement (pixels per second)
    SPEED = 80.0  # Will cross 64px display in ~0.8 seconds
    
    def __init__(self, x_position, y_position, star_image):
        """Initialize a star animation.
        
        Args:
            x_position: X position of player (for reference, star still starts from left)
            y_position: Y position where star should travel (aligned with player score)
            star_image: pygame.Surface for the star image
        """
        self.y = y_position
        self.star_image = star_image
        self.x = -star_image.get_width() if star_image else -10  # Start off-screen left
        self.active = True
        
    def update(self, dt):
        """Update star position.
        
        Args:
            dt: Delta time in seconds
        """
        if not self.active:
            return
        
        # Move star from left to right
        self.x += self.SPEED * dt
        
        # Deactivate when star goes off screen right
        if self.star_image:
            if self.x > 64 + self.star_image.get_width():
                self.active = False
        else:
            if self.x > 64:
                self.active = False
    
    def render(self, surface):
        """Render the star.
        
        Args:
            surface: Pygame surface to render on (secondary display)
        """
        if not self.active or not self.star_image:
            return
        
        # Center star vertically on the y position
        img_rect = self.star_image.get_rect()
        img_rect.centerx = int(self.x)
        img_rect.centery = int(self.y)
        surface.blit(self.star_image, img_rect)
    
    def is_complete(self):
        """Check if animation has finished.
        
        Returns:
            bool: True if animation is complete, False otherwise
        """
        return not self.active

