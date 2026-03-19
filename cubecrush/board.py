import pygame
import random
from cube import Cube
from player import Player
from column import Column
from constants import (
    CUBE_SIZE,
    CUBE_SPAWN_INTERVAL,
    FULL_BOARD_TIMEOUT,
    FPS,
    SINGLE_BUBBLE_EXPLODE_SOUND,
    MULTI_BUBBLE_EXPLODE_SOUND,
)


class Board:
    def __init__(self, width, height, x=4, y=0, num_columns=4, colors=None):
        """Initialize an empty game board"""
        self.width = width
        self.height = height
        self.x = x
        self.y = y
        self.num_columns = num_columns
        self.colors = colors or ["red", "pur", "blu", "gre", "yel"]

        # Column settings
        self.columns = []

        # Full column timeout settings (synchronized across all columns)
        self.full_time_start = 0  # When all columns became full
        self.is_waiting_full_timeout = False

        # Player setup
        self.players = [
            Player(1),  # Player 1 (White)
            Player(2),  # Player 2 (Yellow)
            Player(3),  # Player 3 (Red)
            Player(4),  # Player 4 (Green)
        ]

        # Create columns
        column_width = CUBE_SIZE
        for i in range(self.num_columns):
            x_pos = x + (i * column_width)
            self.add_column(x_pos, column_width)

    def add_column(self, x_position, width):
        """Add a new column at the specified x position"""
        new_column = Column(x_position, self.y, width=width, colors=self.colors)
        self.columns.append(new_column)
        return new_column

    def _get_cube_at_grid(self, col, row):
        """Get cube at specific column and row position"""
        if col < 0 or col >= len(self.columns):
            return None

        column = self.columns[col]
        if row < 0 or row >= len(column.cubes):
            return None

        return column.cubes[row]

    def _find_grid_position(self, position):
        """Find grid coordinates from screen position"""
        x, y = position

        # Find which column contains this position
        for col_idx, column in enumerate(self.columns):
            if column.x <= x < column.x + column.width:
                # Found the column, now find the row
                for row_idx, cube in enumerate(column.cubes):
                    if cube.contains_point(position):
                        return (col_idx, row_idx, cube)

        return (None, None, None)

    def _find_matching_cubes(self, col_idx, row_idx, color_name):
        """Find all connected cubes with the same color"""
        to_check = [(col_idx, row_idx)]
        checked = set()
        matches = []

        while to_check:
            current = to_check.pop(0)
            c_col, c_row = current

            if current in checked:
                continue

            checked.add(current)

            # Get the cube at this position
            cube = self._get_cube_at_grid(c_col, c_row)
            if cube is None or cube.disappearing:
                continue

            # Check if it matches the color
            if cube.color_name == color_name:
                matches.append(current)

                # Check adjacent positions (4 directions)
                directions = [
                    (c_col + 1, c_row),  # right
                    (c_col - 1, c_row),  # left
                    (c_col, c_row + 1),  # above
                    (c_col, c_row - 1),  # below
                ]

                for next_pos in directions:
                    if next_pos not in checked:
                        to_check.append(next_pos)

        return matches

    def update(self):
        """Update board state"""
        current_time = pygame.time.get_ticks()

        # First update all columns
        for column in self.columns:
            column.update()

        # Check if any columns are still animating
        any_animating = any(column.is_animating for column in self.columns)

        # Check which columns are full
        full_columns = [column for column in self.columns if column.is_full()]
        all_columns_full = len(full_columns) == len(self.columns)

        # If all columns became full and no animations are running, start the timeout
        if all_columns_full and not any_animating and not self.is_waiting_full_timeout:
            self.full_time_start = current_time
            self.is_waiting_full_timeout = True

        # If we had all columns full but now at least one is not full, reset the timeout
        elif not all_columns_full:
            self.is_waiting_full_timeout = False

        # Check if the timeout has expired while all columns are still full
        if self.is_waiting_full_timeout and all_columns_full and not any_animating:
            if current_time - self.full_time_start >= FULL_BOARD_TIMEOUT:
                # Play multi-bubble explosion sound for all bottom cubes being removed
                try:
                    pygame.mixer.Sound(MULTI_BUBBLE_EXPLODE_SOUND).play()
                except pygame.error as e:
                    print(f"Unable to play multi-bubble explode sound: {e}")

                # Remove bottom cubes from all columns
                for column in self.columns:
                    column.remove_bottom_cube()

                # Reset the timeout after removing cubes
                self.is_waiting_full_timeout = False

    def handle_click(self, position, player_id):
        """Handle click on the board for a specific player"""
        # Find which cube was clicked
        col_idx, row_idx, cube = self._find_grid_position(position)

        if cube is None:
            return False

        # Don't handle clicks during animation
        if any(column.is_animating for column in self.columns):
            return False

        # Find all connected matching cubes
        matches = self._find_matching_cubes(col_idx, row_idx, cube.color_name)

        # Only process if we found at least 1 cube (can change this to require more)
        if len(matches) >= 1:
            # Play appropriate sound effect based on number of matches
            try:
                if len(matches) == 1:
                    # Play single bubble explosion sound
                    pygame.mixer.Sound(SINGLE_BUBBLE_EXPLODE_SOUND).play()
                else:
                    # Play multiple bubble explosion sound
                    pygame.mixer.Sound(MULTI_BUBBLE_EXPLODE_SOUND).play()
            except pygame.error as e:
                print(f"Unable to play bubble explode sound: {e}")

            # Start disappear animation for all matched cubes
            for match_col, match_row in matches:
                self.columns[match_col].cubes[match_row].start_disappearing()

            # Set animating flag for all affected columns
            affected_columns = set(col for col, _ in matches)
            for col_idx in affected_columns:
                self.columns[col_idx].is_animating = True

            # Award points to the player who made the move
            player_index = player_id - 1  # Convert to 0-based index
            if 0 <= player_index < len(self.players):
                self.players[player_index].add_points(len(matches))

            return True

        return False

    def render(self, screen):
        """Draw the board to the screen"""
        # Draw each column
        for column in self.columns:
            column.render(screen)

        # Draw timeout bars when all columns are full
        if self.is_waiting_full_timeout:
            current_time = pygame.time.get_ticks()
            elapsed_time = (
                current_time - self.full_time_start
            )  # Time in milliseconds since timeout started
            half_timeout = FULL_BOARD_TIMEOUT // 2  # 15 seconds in milliseconds

            # Bar dimensions
            bar1_rect = pygame.Rect(0, 0, 4, 128)  # Vertical bar (x, y, width, height)
            bar2_rect = pygame.Rect(
                4, 124, 128, 4
            )  # Horizontal bar (x, y, width, height)

            # Calculate fill amounts
            if elapsed_time > half_timeout:  # First half of timeout (15-30 seconds)
                # Bar 2 fills from 0% to 100% during first half
                bar2_progress = min(
                    1.0, (FULL_BOARD_TIMEOUT - elapsed_time) / half_timeout
                )
                bar2_width = int(124 * bar2_progress)

                # Draw horizontal bar (fully filled)
                if bar2_width > 0:
                    filled_rect = pygame.Rect(128 - bar2_width, 124, bar2_width, 4)
                    pygame.draw.rect(screen, (255, 255, 255), filled_rect)  # White fill

                # Vertical bar not filled yet
            else:  # Second half of timeout (0-15 seconds)
                # Bar 2 is fully filled
                pygame.draw.rect(screen, (255, 255, 255), bar2_rect)  # White fill

                # Bar 1 fills from 0% to 100% during second half
                bar1_progress = min(1.0, (half_timeout - elapsed_time) / half_timeout)
                bar1_height = int(128 * bar1_progress)

                # Draw vertical bar (partially filled from bottom up)
                if bar1_height > 0:
                    y_pos = 128 - bar1_height
                    filled_rect = pygame.Rect(0, y_pos, 4, bar1_height)
                    pygame.draw.rect(screen, (255, 255, 255), filled_rect)  # White fill
        else:
            pygame.draw.rect(screen, (255, 255, 255), (0, 0, 4, 128))
            pygame.draw.rect(screen, (255, 255, 255), (4, 124, 128, 4))
