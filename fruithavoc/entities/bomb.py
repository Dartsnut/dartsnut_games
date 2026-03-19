"""Bomb entity for gameplay."""

import random
import math
import pygame


class Bomb:
    """Represents a bomb that moves in random directions."""
    
    # Class-level storage for bomb image (shared across all instances)
    bomb_image = None

    def __init__(self, x, y, speed, penalty=-20, bomb_image=None, target_x=None, target_y=None):
        """Initialize a bomb.
        
        Args:
            x: Initial x position
            y: Initial y position
            speed: Speed of movement (pixels per frame)
            penalty: Points penalty when hit
            bomb_image: Bomb image surface. If None, uses class-level bomb_image.
            target_x: Target x position to aim toward (default: center of screen)
            target_y: Target y position to aim toward (default: center of screen)
        """
        self.x = x
        self.y = y
        self.speed = speed
        self.penalty = penalty
        self.active = True
        
        # Set bomb image (use provided image or class-level)
        if bomb_image is not None:
            Bomb.bomb_image = bomb_image
        elif Bomb.bomb_image is None:
            Bomb.bomb_image = None
        
        # Calculate direction toward target (default to center of screen)
        screen_width = 128
        screen_height = 128
        target_x = target_x if target_x is not None else screen_width / 2
        target_y = target_y if target_y is not None else screen_height / 2
        
        # Calculate direction vector toward target
        dx = target_x - x
        dy = target_y - y
        distance = math.sqrt(dx * dx + dy * dy)
        
        if distance > 0:
            # Normalize direction and multiply by speed
            self.velocity_x = (dx / distance) * speed
            self.velocity_y = (dy / distance) * speed
        else:
            # If already at target, use random direction as fallback
            angle = random.uniform(0, 2 * math.pi)
            self.velocity_x = math.cos(angle) * speed
            self.velocity_y = math.sin(angle) * speed
        
        # Get the bomb image surface and create mask for collision detection
        if Bomb.bomb_image:
            self.bomb_image = Bomb.bomb_image
            # Create mask for collision detection (automatically handles transparency)
            self.mask = pygame.mask.from_surface(self.bomb_image)
            self.rect = self.bomb_image.get_rect()
            # Keep radius for off-screen detection
            img_w, img_h = self.bomb_image.get_size()
            avg_size = (img_w + img_h) // 2
            self.radius = max(avg_size // 2, 10)  # At least 10 pixels radius
        else:
            # Fallback if no image available
            self.bomb_image = None
            self.mask = None
            self.rect = None
            self.radius = 10  # Default radius

    def update(self, dt):
        """Update bomb position. Bombs disappear when off screen.
        
        Args:
            dt: Delta time in seconds
        """
        if not self.active:
            return
        
        # Move in direction
        self.x += self.velocity_x * dt * 60  # Scale by 60 for FPS
        self.y += self.velocity_y * dt * 60
        
        # Check if bomb is off screen from any direction
        screen_width = 128
        screen_height = 128
        
        # Deactivate if bomb goes off screen from any edge
        if (self.x < -self.radius or 
            self.x > screen_width + self.radius or
            self.y < -self.radius or 
            self.y > screen_height + self.radius):
            self.active = False

    def check_collision(self, x, y):
        """Check if a point collides with this bomb using mask-based collision.
        Ignores transparent pixels.
        
        Args:
            x: X coordinate of point
            y: Y coordinate of point
            
        Returns:
            bool: True if collision detected (point hits non-transparent pixel)
        """
        if not self.active or not self.mask or not self.rect:
            return False
        
        # Update rect position to match bomb position
        self.rect.center = (int(self.x), int(self.y))
        
        # Quick bounds check first
        if not self.rect.collidepoint(x, y):
            return False
        
        # Convert point to local coordinates relative to the image
        local_x = int(x - self.rect.left)
        local_y = int(y - self.rect.top)
        
        # Verify mask size matches image size for safety
        mask_size = self.mask.get_size()
        img_size = self.bomb_image.get_size() if self.bomb_image else (0, 0)
        
        # Check if the point hits a non-transparent pixel
        # Only return True if mask explicitly has a non-transparent pixel at this location
        try:
            if 0 <= local_x < mask_size[0] and 0 <= local_y < mask_size[1]:
                # get_at returns True for non-transparent pixels, False for transparent
                mask_value = self.mask.get_at((local_x, local_y))
                # Ensure we only return True for actual non-transparent pixels
                return bool(mask_value)
        except (IndexError, AttributeError, TypeError):
            pass
        
        return False

    def render(self, surface):
        """Render the bomb using its image asset.
        
        Args:
            surface: Pygame surface to render on
        """
        if not self.active:
            return
        
        if self.bomb_image:
            # Get image rect and center it on bomb position
            img_rect = self.bomb_image.get_rect()
            img_rect.center = (int(self.x), int(self.y))
            surface.blit(self.bomb_image, img_rect)
        else:
            # Fallback to circle if no image available
            pygame.draw.circle(surface, (255, 0, 0), (int(self.x), int(self.y)), self.radius)
            # Draw black stripes for warning pattern
            pygame.draw.line(surface, (0, 0, 0), 
                            (int(self.x - self.radius), int(self.y)), 
                            (int(self.x + self.radius), int(self.y)), 2)
            pygame.draw.line(surface, (0, 0, 0), 
                            (int(self.x), int(self.y - self.radius)), 
                            (int(self.x), int(self.y + self.radius)), 2)
