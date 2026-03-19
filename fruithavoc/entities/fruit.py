"""Fruit entity for gameplay."""

import random
import pygame


class Fruit:
    """Represents a fruit that drops from the top."""
    
    # Class-level storage for fruit images (shared across all instances)
    # Dictionary mapping fruit type names to their image surfaces
    fruit_images = None
    
    # Available fruit types
    FRUIT_TYPES = ["apple", "avocado", "cheese", "melonwater", "strawberry"]

    def __init__(self, x, y, drop_speed, points=10, fruit_type=None, fruit_images=None, scale=1.0):
        """Initialize a fruit.
        
        Args:
            x: Initial x position
            y: Initial y position
            drop_speed: Speed at which fruit drops (pixels per frame)
            points: Points value when hit
            fruit_type: Type of fruit ("apple", "avocado", "cheese", "melonwater", "strawberry"). 
                        If None, randomly selects.
            fruit_images: Dictionary mapping fruit type names to image surfaces. 
                       If None, uses class-level fruit_images.
            scale: Scale factor for the fruit image (default 1.0)
        """
        self.x = x
        self.y = y
        self.velocity_y = drop_speed
        self.points = points
        self.active = True
        
        # Set fruit images (use provided dict or class-level)
        if fruit_images is not None:
            Fruit.fruit_images = fruit_images
        elif Fruit.fruit_images is None:
            Fruit.fruit_images = {}
        
        # Select fruit type
        if fruit_type is None:
            if Fruit.fruit_images:
                # Randomly select from available fruit types that have images loaded
                available_types = [ft for ft in self.FRUIT_TYPES if ft in Fruit.fruit_images]
                if available_types:
                    self.fruit_type = random.choice(available_types)
                else:
                    # Fallback to first fruit type if none loaded
                    self.fruit_type = self.FRUIT_TYPES[0] if self.FRUIT_TYPES else "apple"
            else:
                self.fruit_type = self.FRUIT_TYPES[0] if self.FRUIT_TYPES else "apple"
        else:
            self.fruit_type = fruit_type
        
        # Store scale for cut animations
        self.scale = scale
        
        # Get the fruit image surface and scale it
        if Fruit.fruit_images and self.fruit_type in Fruit.fruit_images:
            base_image = Fruit.fruit_images[self.fruit_type]
            
            if scale != 1.0:
                # Scale the image
                base_w, base_h = base_image.get_size()
                new_w = int(base_w * scale)
                new_h = int(base_h * scale)
                self.fruit_image = pygame.transform.scale(base_image, (new_w, new_h))
            else:
                self.fruit_image = base_image
            
            # Create mask for collision detection (automatically handles transparency)
            self.mask = pygame.mask.from_surface(self.fruit_image)
            self.rect = self.fruit_image.get_rect()
        else:
            # Fallback if no images available
            self.fruit_image = None
            self.mask = None
            self.rect = None

    def update(self, dt):
        """Update fruit position.
        
        Args:
            dt: Delta time in seconds
        """
        if not self.active:
            return
        
        # Move downward
        self.y += self.velocity_y * dt * 60  # Scale by 60 for FPS
        
        # Check if off screen (below main display)
        if self.y > 118:
            self.active = False

    def check_collision(self, x, y):
        """Check if a point collides with this fruit using mask-based collision.
        Ignores transparent pixels.
        
        Args:
            x: X coordinate of point
            y: Y coordinate of point
            
        Returns:
            bool: True if collision detected (point hits non-transparent pixel)
        """
        if not self.active or not self.mask or not self.rect:
            return False
        
        # Update rect position to match fruit position
        self.rect.center = (int(self.x), int(self.y))
        
        # Quick bounds check first
        if not self.rect.collidepoint(x, y):
            return False
        
        # Convert point to local coordinates relative to the image
        local_x = int(x - self.rect.left)
        local_y = int(y - self.rect.top)
        
        # Check if the point hits a non-transparent pixel
        # Only return True if mask explicitly has a non-transparent pixel at this location
        try:
            if 0 <= local_x < self.mask.get_size()[0] and 0 <= local_y < self.mask.get_size()[1]:
                # get_at returns True for non-transparent pixels, False for transparent
                mask_value = self.mask.get_at((local_x, local_y))
                # Ensure we only return True for actual non-transparent pixels
                return bool(mask_value)
        except (IndexError, AttributeError, TypeError):
            pass
        
        return False

    def render(self, surface):
        """Render the fruit using its image asset.
        
        Args:
            surface: Pygame surface to render on
        """
        if not self.active:
            return
        
        if self.fruit_image:
            # Get image rect and center it on fruit position
            img_rect = self.fruit_image.get_rect()
            img_rect.center = (int(self.x), int(self.y))
            surface.blit(self.fruit_image, img_rect)
        else:
            # Fallback to circle if no image available
            pygame.draw.circle(surface, (255, 100, 100), (int(self.x), int(self.y)), 8)
