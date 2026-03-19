import pygame
import random
from cube import Cube
from constants import CUBE_SIZE, CUBE_SPAWN_INTERVAL, FULL_BOARD_TIMEOUT, FPS


class Column:
    def __init__(self, x, y, width=CUBE_SIZE, height=CUBE_SIZE * 4, colors=None):
        """Initialize a column of cubes"""
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.colors = colors or ["red", "pur", "blu", "gre", "yel"]

        # Column data
        self.cubes = []
        self.max_cubes = height // CUBE_SIZE
        self.center_x = x + (width // 2) - (CUBE_SIZE // 2)

        # Timer for adding cubes
        self.last_cube_time = pygame.time.get_ticks()

        # Fast respawn settings
        self.fast_respawn = False
        self.fast_respawn_interval = int((CUBE_SIZE / 8) * (1000 / FPS))  # ~67ms

        # Track state transitions
        self.was_full = False
        self.pending_fast_respawn = False
        self.is_animating = False
        self.initial_fill()

    def is_full(self):
        """Check if column is full"""
        return len(self.cubes) >= self.max_cubes

    def cubes_are_at_target(self):
        """Check if all cubes are at their target positions"""
        return all(cube.is_at_target() for cube in self.cubes)

    def has_disappearing_cubes(self):
        """Check if any cubes are in disappear animation"""
        return any(cube.is_disappearing() for cube in self.cubes)

    def _update_target_positions(self):
        """Update the target positions of all cubes"""
        for i, cube in enumerate(self.cubes):
            # Calculate proper position (bottom to top)
            target_y = self.y + self.height - (i + 1) * CUBE_SIZE
            cube.target_y = target_y

    def update(self):
        """Update column state"""
        current_time = pygame.time.get_ticks()

        # Update existing cubes
        for cube in self.cubes:
            cube.update()

        # Remove cubes whose disappearing animation has completed
        self.cubes = [cube for cube in self.cubes if not cube.should_remove()]

        # Check if any cubes are still animating
        cubes_are_falling = not self.cubes_are_at_target()
        self.is_animating = cubes_are_falling or self.has_disappearing_cubes()

        # Check if column became not full
        is_full = self.is_full()
        if self.was_full and not is_full:
            # Column went from full to not full - flag for pending fast respawn
            self.pending_fast_respawn = True
            self.is_animating = True
            self._update_target_positions()

        # If we have a pending fast respawn and animations have completed
        if self.pending_fast_respawn and not self.is_animating:
            # Now that all animations are done, activate fast respawn
            self.fast_respawn = True
            self.last_cube_time = current_time - self.fast_respawn_interval
            self.pending_fast_respawn = False

        # If column is full again, deactivate fast respawn mode
        if is_full:
            self.fast_respawn = False
            self.pending_fast_respawn = False

        # Update full state tracking
        self.was_full = is_full

        # Determine which interval to use based on mode
        current_interval = (
            self.fast_respawn_interval if self.fast_respawn else CUBE_SPAWN_INTERVAL
        )

        # Only add new cubes if not currently animating
        if (
            not self.is_animating
            and current_time - self.last_cube_time >= current_interval
            and not self.is_full()
        ):
            self.spawn_cube()
            self.last_cube_time = current_time

        # Update target positions if animations finished
        if not self.is_animating:
            self._update_target_positions()

    def remove_bottom_cube(self):
        """Remove the bottom cube from the column after timeout"""
        if self.cubes:
            # Start disappear animation for the bottom cube
            self.cubes[0].start_disappearing()
            self.is_animating = True

            # Make sure we refresh the last_cube_time so a new cube spawns when there's room
            self.last_cube_time = pygame.time.get_ticks() - CUBE_SPAWN_INTERVAL
            return True
        return False

    def initial_fill(self):
        """Fill the column with cubes at the start of the game"""
        for _ in range(self.max_cubes):
            target_y = self.y + self.height - (len(self.cubes) + 1) * CUBE_SIZE
            new_cube = Cube(
                self.center_x,
                target_y,
                CUBE_SIZE,
                random.choice(self.colors),
            )
            new_cube.target_y = target_y
            self.cubes.append(new_cube)
            self.is_animating = True

    def spawn_cube(self):
        """Spawn a new cube at the top of the column"""
        # Calculate target position for the new cube (bottom to top)
        target_y = self.y + self.height - (len(self.cubes) + 1) * CUBE_SIZE

        # Start the cube above the board for spawn animation
        start_y = -CUBE_SIZE

        # Create a new cube with random color and appearing animation
        new_cube = Cube(
            self.center_x,
            start_y,
            CUBE_SIZE,
            random.choice(self.colors),
            appearing=False,  # Not showing appearing animation when spawning
        )
        new_cube.target_y = target_y
        self.cubes.append(new_cube)
        self.is_animating = True

    def render(self, screen):
        """Render the column"""
        # Draw each cube
        for cube in self.cubes:
            cube.render(screen)
