import os
import pygame
import random

# Import constants
from constants import (
    DISAPPEAR_DURATION,
    APPEAR_HIDDEN_DURATION,
    APPEAR_STAGE_DURATION,
    FLASH_STAGE_DURATION,
    BOOM_STAGE_DURATION,
    BOX_IMAGES_DIR,
)


class Cube:
    # Class-level cache for cube images
    _image_cache = {}

    # Appearance animation stages
    APPEAR_STAGE_HIDDEN = 0  # Show nothing for 1 second
    APPEAR_STAGE_1 = 1  # comeout1.png
    APPEAR_STAGE_2 = 2  # comeout2.png
    APPEAR_COMPLETE = 3  # box.png

    # Flash animation stages
    FLASH_INACTIVE = 0  # Not flashing
    FLASH_STAGE_1 = 1  # light1.png
    FLASH_STAGE_2 = 2  # light2.png
    FLASH_STAGE_3 = 3  # light3.png
    FLASH_STAGE_4 = 4  # light4.png

    # Disappear animation stages
    BOOM_STAGE_1 = 0  # boom1.png
    BOOM_STAGE_2 = 1  # boom2.png
    BOOM_STAGE_3 = 2  # boom3.png
    BOOM_STAGE_4 = 3  # boom4.png
    BOOM_COMPLETE = 4  # Animation complete, remove cube

    def __init__(self, x, y, size, color_name, appearing=True):
        """Initialize a cube"""
        self.x = x
        self.y = y
        self.target_y = y  # Target Y position for animation
        self.size = size
        self.color_name = color_name
        self.fall_speed = 2  # Pixels per frame

        # Disappear animation properties
        self.disappearing = False
        self.disappear_start_time = 0
        self.boom_stage = self.BOOM_STAGE_1

        # Appear animation properties
        self.appearing = appearing
        self.appear_start_time = pygame.time.get_ticks() if appearing else 0
        self.appear_stage = (
            self.APPEAR_STAGE_HIDDEN if appearing else self.APPEAR_COMPLETE
        )

        # Flash animation properties
        self.flashing = False
        self.flash_stage = self.FLASH_INACTIVE
        self.flash_start_time = 0
        self.flash_decision_time = 0

        # Load all the cube images
        self._load_images()

    def _get_image_key(self, image_type):
        """Generate a key for the image cache"""
        return f"{self.color_name}_{image_type}"

    def _load_images(self):
        """Load or get cached cube images for all stages"""
        # Load main box image
        box_key = self._get_image_key("box")
        if box_key not in Cube._image_cache:
            try:
                image_path = os.path.join(BOX_IMAGES_DIR, f"{self.color_name}box.png")
                image = pygame.image.load(image_path)
                # Scale image if needed
                if image.get_width() != self.size or image.get_height() != self.size:
                    image = pygame.transform.scale(image, (self.size, self.size))
                Cube._image_cache[box_key] = image
            except pygame.error:
                print(f"Error loading image: {image_path}")
                # Create a fallback colored square
                image = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
                pygame.draw.rect(image, (255, 0, 0, 255), (0, 0, self.size, self.size))
                Cube._image_cache[box_key] = image

        # Load comeout1 image
        comeout1_key = self._get_image_key("comeout1")
        if comeout1_key not in Cube._image_cache:
            try:
                image_path = os.path.join(
                    BOX_IMAGES_DIR, f"{self.color_name}comeout1.png"
                )
                image = pygame.image.load(image_path)
                if image.get_width() != self.size or image.get_height() != self.size:
                    image = pygame.transform.scale(image, (self.size, self.size))
                Cube._image_cache[comeout1_key] = image
            except pygame.error:
                print(f"Error loading image: {image_path}")
                # Fall back to using the box image
                Cube._image_cache[comeout1_key] = Cube._image_cache[box_key]

        # Load comeout2 image
        comeout2_key = self._get_image_key("comeout2")
        if comeout2_key not in Cube._image_cache:
            try:
                image_path = os.path.join(
                    BOX_IMAGES_DIR, f"{self.color_name}comeout2.png"
                )
                image = pygame.image.load(image_path)
                if image.get_width() != self.size or image.get_height() != self.size:
                    image = pygame.transform.scale(image, (self.size, self.size))
                Cube._image_cache[comeout2_key] = image
            except pygame.error:
                print(f"Error loading image: {image_path}")
                # Fall back to using the box image
                Cube._image_cache[comeout2_key] = Cube._image_cache[box_key]

        # Load light1-4 images (for flash animation)
        for i in range(1, 5):
            light_key = self._get_image_key(f"light{i}")
            if light_key not in Cube._image_cache:
                try:
                    image_path = os.path.join(
                        BOX_IMAGES_DIR, f"{self.color_name}light{i}.png"
                    )
                    image = pygame.image.load(image_path)
                    if (
                        image.get_width() != self.size
                        or image.get_height() != self.size
                    ):
                        image = pygame.transform.scale(image, (self.size, self.size))
                    Cube._image_cache[light_key] = image
                except pygame.error:
                    print(f"Error loading image: {image_path}")
                    # Fall back to using the box image for light frames
                    Cube._image_cache[light_key] = Cube._image_cache[box_key]

        # Load boom1-4 images (for disappearing animation)
        for i in range(1, 5):
            boom_key = self._get_image_key(f"boom{i}")
            if boom_key not in Cube._image_cache:
                try:
                    image_path = os.path.join(
                        BOX_IMAGES_DIR, f"{self.color_name}boom{i}.png"
                    )
                    image = pygame.image.load(image_path)
                    if (
                        image.get_width() != self.size
                        or image.get_height() != self.size
                    ):
                        image = pygame.transform.scale(image, (self.size, self.size))
                    Cube._image_cache[boom_key] = image
                except pygame.error:
                    print(f"Error loading image: {image_path}")
                    # Fall back to using the box image for boom frames
                    Cube._image_cache[boom_key] = Cube._image_cache[box_key]

    def start_disappearing(self):
        """Start the disappear animation"""
        self.disappearing = True
        self.disappear_start_time = pygame.time.get_ticks()
        self.boom_stage = self.BOOM_STAGE_1
        self.flashing = False  # Stop any flashing when disappearing

    def is_disappearing(self):
        """Check if cube is currently in disappear animation"""
        return self.disappearing

    def should_remove(self):
        """Check if cube should be removed (animation complete)"""
        if not self.disappearing:
            return False

        return self.boom_stage >= self.BOOM_COMPLETE

    def update(self):
        """Update cube state"""
        # Animate falling
        if self.y < self.target_y:
            self.y = min(self.y + self.fall_speed, self.target_y)
        elif self.y > self.target_y:
            self.y = max(self.y - self.fall_speed, self.target_y)

        current_time = pygame.time.get_ticks()

        # Update disappear animation (boom sequence)
        if self.disappearing:
            elapsed = current_time - self.disappear_start_time
            stage_time = elapsed // BOOM_STAGE_DURATION

            # Update boom stage based on elapsed time
            if stage_time < 4:  # We have 4 boom stages (0-3)
                self.boom_stage = stage_time
            else:
                self.boom_stage = self.BOOM_COMPLETE

        # Update flash animation if active
        elif self.flashing:
            elapsed = current_time - self.flash_start_time
            stage_time = elapsed // FLASH_STAGE_DURATION

            # Update flash stage based on elapsed time
            if stage_time < 4:  # We have 4 flash stages (1-4)
                self.flash_stage = stage_time + 1  # +1 because stages are 1-indexed
            else:
                # Flash animation complete, return to normal
                self.flashing = False
                self.flash_stage = self.FLASH_INACTIVE

        # Update appear animation stages
        elif self.appearing:
            elapsed = current_time - self.appear_start_time

            if (
                self.appear_stage == self.APPEAR_STAGE_HIDDEN
                and elapsed >= APPEAR_HIDDEN_DURATION
            ):
                # Transition from hidden to first visible stage
                self.appear_stage = self.APPEAR_STAGE_1
                self.appear_start_time = current_time

            elif (
                self.appear_stage == self.APPEAR_STAGE_1
                and elapsed >= APPEAR_STAGE_DURATION
            ):
                # Transition to second stage
                self.appear_stage = self.APPEAR_STAGE_2
                self.appear_start_time = current_time

            elif (
                self.appear_stage == self.APPEAR_STAGE_2
                and elapsed >= APPEAR_STAGE_DURATION
            ):
                # Transition to final stage (complete)
                self.appear_stage = self.APPEAR_COMPLETE
                self.appearing = False
        else:
            if current_time - self.flash_decision_time >= 5000:
                # 50% chance to enter flash state
                if random.random() < 0.5:
                    self.flashing = True
                    self.flash_stage = self.FLASH_STAGE_1
                    self.flash_start_time = current_time
                self.flash_decision_time = current_time

    def contains_point(self, point):
        """Check if the cube contains the given point"""
        # Disappearing or appearing cubes can't be clicked
        if self.disappearing or self.appearing:
            return False

        x, y = point
        return self.x <= x <= self.x + self.size and self.y <= y <= self.y + self.size

    def is_at_target(self):
        """Check if the cube has reached its target position"""
        return self.y == self.target_y

    def render(self, screen):
        """Draw the cube to the screen based on its current state"""
        # Don't render anything during hidden stage
        if self.appearing and self.appear_stage == self.APPEAR_STAGE_HIDDEN:
            return

        # Determine which image to use
        image_type = "box"  # Default image type

        if self.disappearing:
            # Select boom image based on current stage (1-4)
            if self.boom_stage < self.BOOM_COMPLETE:
                image_type = f"boom{self.boom_stage + 1}"  # boom1, boom2, etc.
            else:
                return  # Don't render anything if boom animation is complete
        elif self.flashing:
            # Select light image based on current stage (1-4)
            if self.flash_stage >= self.FLASH_STAGE_1:
                image_type = f"light{self.flash_stage}"  # light1, light2, etc.
        elif self.appearing:
            # Select image based on appear stage
            if self.appear_stage == self.APPEAR_STAGE_1:
                image_type = "comeout1"
            elif self.appear_stage == self.APPEAR_STAGE_2:
                image_type = "comeout2"

        # Get the appropriate image from cache
        image_key = self._get_image_key(image_type)
        image = Cube._image_cache.get(image_key)

        if image:
            # Draw the image
            screen.blit(image, (self.x, self.y))
