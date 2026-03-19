import sys
import pygame
import numpy as np
from PIL import Image

# Check if running on Linux to import pixeldarts
if sys.platform == "linux":
    try:
        from pydartsnut import Dartsnut
    except ImportError:
        print("Warning: pixeldarts module not found. Dart functionality will be disabled.")
else:
    sys.path.append("..")
    from mock_dartsnut import Dartsnut


class Machine:
    """
    Handles interaction with the physical dart machine hardware.
    Provides methods for displaying images on the machine and reading dart positions.
    """
    
    def __init__(self, screen_width, screen_height):
        """
        Initialize the machine interface.
        
        Args:
            screen_width (int): Width of the display area
            screen_height (int): Height of the display area
        """
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.is_linux = sys.platform == "linux"
        self.dart_positions = None
        self.dartsnut = Dartsnut()
        
    def update_frame_buffer(self, screen):
        """
        Update the frame buffer with the current screen content.
        
        Args:
            screen (pygame.Surface): The current game screen surface
        """
        if not self.is_linux:
            return
            
        # Convert Pygame surface to a format suitable for the dart machine
        # pygame_surface_data = pygame.image.tostring(screen, 'RGB', False)
        # img = Image.frombytes('RGB', (self.screen_width, self.screen_height), pygame_surface_data, 'raw')
        
        # Send the frame buffer to the dart machine
        try:
            self.dartsnut.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
            )
        except NameError:
            # pixeldarts module not available
            pass
        
    def get_hit(self):
        """
        Get the current positions of the darts.
        
        Returns:
            list: List of dart positions, or empty list if not on Linux
        """
        if not self.is_linux:
            return None
            
        try:
            darts = self.dartsnut.get_darts()
            if self.dart_positions is None:
                self.dart_positions = darts
                return None
            for i, dart in enumerate(darts):
                hit = None
                if dart != [-1, -1]:
                    old_x, old_y = self.dart_positions[i]
                    new_x, new_y = dart
                    if abs(old_x - new_x) > 4 or abs(old_y - new_y) > 4:
                        if i % 4 == 0:
                            hit = ("gre", dart)
                        elif i % 4 == 1:
                            hit = ("yel", dart)
                        elif i % 4 == 2:
                            hit = ("blu", dart)
                        elif i % 4 == 3:
                            hit = ("red", dart)
                        else:
                            hit = None
                        break
            self.dart_positions = darts
            return hit
        except NameError:
            # pixeldarts module not available
            return []
            
    def is_dart_thrown(self, dart_index=0):
        """
        Check if a dart has been thrown (not at origin position).
        
        Args:
            dart_index (int): Index of the dart to check
            
        Returns:
            bool: True if dart has been thrown, False otherwise
        """
        if not self.is_linux:
            return False
            
        try:
            darts = self.dartsnut.get_darts()
            if dart_index < len(darts):
                dart = darts[dart_index]
                # Check if dart is not at origin [0,0] and not at [255,255] (invalid position)
                return dart != [0, 0] and dart != [255, 255]
            return False
        except NameError:
            # pixeldarts module not available
            return False
