import sys
import pygame
import numpy as np
from PIL import Image

from pydartsnut import Dartsnut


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
        Get the current positions of the darts and detect hits.
        Uses the same color mapping as splashgame: [blue, red, green, yellow] -> [3, 0, 2, 1]

        Returns:
            tuple or None: (color_name, [x, y]) if a hit is detected, None otherwise
        """
        try:
            darts = self.dartsnut.get_darts()
            if self.dart_positions is None:
                self.dart_positions = darts
                return None

            # Map dart indices to color names (matching splashgame's DART_TO_COLOR_INDEX)
            # Physical order: [blue, red, green, yellow] -> color_index [3, 0, 2, 1]
            # Color names indexed by color_index: 0:red, 1:yellow, 2:green, 3:blue
            COLOR_NAMES = ["red", "yel", "gre", "blu"]  # Indexed by color_index
            DART_TO_COLOR_INDEX = [
                3,
                0,
                2,
                1,
            ]  # Same as splashgame: maps dart_index % 4 to color_index

            for i, dart in enumerate(darts):
                if dart != [-1, -1] and len(dart) >= 2:
                    old_x, old_y = (
                        self.dart_positions[i]
                        if self.dart_positions[i] != [-1, -1]
                        else [0, 0]
                    )
                    new_x, new_y = dart[0], dart[1]

                    # Check if dart has moved significantly (threshold of 4 pixels)
                    if abs(old_x - new_x) > 4 or abs(old_y - new_y) > 4:
                        # Map dart index to color using same logic as splashgame
                        color_index = DART_TO_COLOR_INDEX[i % 4]
                        color_name = COLOR_NAMES[color_index]
                        hit = (color_name, [new_x, new_y])
                        self.dart_positions = darts
                        return hit

            self.dart_positions = darts
            return None
        except (NameError, AttributeError, IndexError):
            # pydartsnut module not available or error accessing darts
            return None

    def is_dart_thrown(self, dart_index=0):
        """
        Check if a dart has been thrown (not at origin position).

        Args:
            dart_index (int): Index of the dart to check

        Returns:
            bool: True if dart has been thrown, False otherwise
        """
        try:
            darts = self.dartsnut.get_darts()
            if dart_index < len(darts):
                dart = darts[dart_index]
                # Check if dart is valid and not at invalid positions
                if dart == [-1, -1] or len(dart) < 2:
                    return False
                # Check if dart is not at origin [0,0] and not at [255,255] (invalid position)
                return (
                    dart[0] != 0 and dart[1] != 0 and dart[0] != 255 and dart[1] != 255
                )
            return False
        except (NameError, AttributeError, IndexError):
            # pydartsnut module not available or error accessing darts
            return False
