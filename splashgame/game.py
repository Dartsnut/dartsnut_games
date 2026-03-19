"""
Main game logic for the Splash Game.
"""

import pygame
import numpy as np
import random
import math
import sys
from typing import List
from enum import Enum
from pydartsnut import Dartsnut

# Import configuration
from config import (
    DISPLAY_WIDTH,
    DISPLAY_HEIGHT,
    PLAYFIELD_HEIGHT,
    TARGET_FPS,
    DART_TO_COLOR_INDEX,
    SPECIAL_BULLET_RADIUS,
    SPECIAL_BULLET_SPAWN_PROBABILITY,
    SPECIAL_BULLET_SPLASH_COUNT,
    SPECIAL_BULLET_SPLASH_DELAY,
    EXPLOSIVE_BULLET_SPAWN_PROBABILITY,
    EXPLOSIVE_BULLET_SPLASH_MULTIPLIER,
    SPLASH_GRID_SIZE,
    SCREEN_FLASH_DURATION,
    SCREEN_FLASH_COLOR,
)

# Import game components
from models import SplashModel
from bullet import SpecialBullet, Bomb
from splash import AnimatedSplash
from renderer import SplashRenderer
from sound_manager import SoundManager
from input_handler import InputHandler


class GameState(Enum):
    START = "START"
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    SUMMARY = "SUMMARY"


class SplashGame:
    """Main pygame application for the splash painting game."""

    # Splash grid patterns
    # fomate off
    # fmt: off
    SPLASH_GRIDS = [
        [
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 
            0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 
            0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 
            0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 
            0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 
            0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 
            0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 
            0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 
            0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 
            0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 
            0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 0, 
            0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 
            0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 
            0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 
            0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 
            0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1, 1, 0, 
            0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 
            0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 0, 1, 1, 0, 
            0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 
            0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        ],
        # Additional splash grids would go here...
    ]
    # fmt: on

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((DISPLAY_WIDTH, DISPLAY_HEIGHT))
        pygame.display.set_caption("Splash Game")
        self.clock = pygame.time.Clock()

        # Game components
        self.model = SplashModel()
        self.renderer = SplashRenderer()
        self.engine = Dartsnut()
        self.special_bullet = SpecialBullet()
        self.bomb = Bomb()
        self.animated_splashes = []  # List of animated splashes
        self.sound_manager = SoundManager()

        # Screen flash effect
        self.screen_flash_active = False
        self.screen_flash_time_remaining = 0.0
        self.screen_flash_bullet_type = ""

        # Game state
        self.state = GameState.START
        self.running = True
        self.game_elapsed_time = 0.0  # Track elapsed game time for progress bar

        # Track previous hardware button states to detect rising edges only
        self.prev_button_states = {
            "btn_a": False,
            "btn_b": False,
            "btn_home": False,
        }

        # Start with title screen music
        self.sound_manager.play_background_music("bgm_title")

        # Input handler for dart debouncing
        self.input_handler = InputHandler(self.engine)
        # Per-dart fired lock so a dart only registers one hit until it disappears
        self.dart_fired_lock = [False for _ in range(12)]

        # Initialize game
        self.model.reset()

    def trigger_screen_flash(self, bullet_type: str) -> None:
        """Trigger a screen flash effect with bullet type display."""
        self.screen_flash_active = True
        self.screen_flash_time_remaining = SCREEN_FLASH_DURATION
        self.screen_flash_bullet_type = bullet_type

    def handle_events(self) -> None:
        """Handle pygame events and engine buttons."""
        for event in pygame.event.get([pygame.QUIT]):
            if event.type == pygame.QUIT:
                self.running = False

        # Handle engine buttons
        buttons = self.engine.get_buttons()
        pressed_b = bool(buttons["btn_b"])  # reset
        pressed_a = bool(buttons["btn_a"])  # start
        pressed_home = bool(buttons["btn_home"])  # pause

        # Rising edge detection (false -> true)
        edge_b = pressed_b and not self.prev_button_states.get("btn_b", False)
        edge_a = pressed_a and not self.prev_button_states.get("btn_a", False)
        edge_home = pressed_home and not self.prev_button_states.get("btn_home", False)

        if edge_b:
            self.sound_manager.play_button_sound()
            self.model.reset()
            self.state = GameState.START
            self.game_elapsed_time = 0.0  # Reset progress bar
            self.sound_manager.play_background_music("bgm_title")
        elif edge_a:
            self.sound_manager.play_button_sound()
            self.state = GameState.PLAYING
            self.game_elapsed_time = 0.0  # Reset progress bar on game start
            self.sound_manager.play_background_music("bgm_play")
        elif edge_home:
            self.sound_manager.play_button_sound()
            self.state = GameState.PAUSED

        # Update previous states after handling
        self.prev_button_states["btn_b"] = pressed_b
        self.prev_button_states["btn_a"] = pressed_a
        self.prev_button_states["btn_home"] = pressed_home

    def update(self) -> None:
        """Update game logic."""
        if self.state == GameState.PLAYING:
            # Update special bullet and bomb timing
            dt = 1.0 / TARGET_FPS  # Approximate delta time
            self.special_bullet.update(dt)
            self.bomb.update(dt)

            # Update game elapsed time for progress bar
            self.game_elapsed_time += dt

            # Check if game time is up (3 minutes)
            if self.game_elapsed_time >= 180.0:
                self.state = GameState.SUMMARY
                self.sound_manager.play_background_music("bgm_summary")
                return

            # Update screen flash effect
            if self.screen_flash_active:
                self.screen_flash_time_remaining -= dt
                if self.screen_flash_time_remaining <= 0:
                    self.screen_flash_active = False

            # Update animated splashes (optimized to avoid O(n) removals)
            active_splashes = []
            for splash in self.animated_splashes:
                if splash.update(dt):
                    # Apply the splash to the model
                    self.model.apply_splash(
                        splash.x, splash.y, splash.color_index, splash.splash_grids
                    )
                if splash.active:
                    active_splashes.append(splash)
            self.animated_splashes = active_splashes

            # Try to spawn a new special bullet if none is active
            total_spawn_probability = (
                SPECIAL_BULLET_SPAWN_PROBABILITY + EXPLOSIVE_BULLET_SPAWN_PROBABILITY
            )
            if (
                not self.special_bullet.active
                and random.random() < total_spawn_probability
            ):
                # Spawn at random position within playfield
                x = random.randint(
                    SPECIAL_BULLET_RADIUS, PLAYFIELD_HEIGHT - SPECIAL_BULLET_RADIUS
                )
                y = random.randint(
                    SPECIAL_BULLET_RADIUS, PLAYFIELD_HEIGHT - SPECIAL_BULLET_RADIUS
                )

                # Choose bullet type based on probability
                rand = random.random()
                if rand < SPECIAL_BULLET_SPAWN_PROBABILITY / total_spawn_probability:
                    self.special_bullet.spawn(x, y, "normal")
                else:
                    self.special_bullet.spawn(x, y, "explosive")

            # Try to spawn a bomb if none is active
            from config import BOMB_SPAWN_PROBABILITY  # local import to avoid circulars

            if (not self.bomb.active) and random.random() < BOMB_SPAWN_PROBABILITY:
                bx = random.randint(
                    SPECIAL_BULLET_RADIUS * 2,
                    PLAYFIELD_HEIGHT - SPECIAL_BULLET_RADIUS * 2,
                )
                by = random.randint(
                    SPECIAL_BULLET_RADIUS * 2,
                    PLAYFIELD_HEIGHT - SPECIAL_BULLET_RADIUS * 2,
                )
                owner_color_index = random.randint(0, 3)
                self.bomb.spawn(bx, by, owner_color_index)

            # Get new dart hits from input handler and process via centralized handler
            dart_hits = self.input_handler.get_dart_hits()
            for dart_index, x, y in dart_hits:
                self._handle_dart_hit(dart_index, x, y)

            # Reset locks for darts that are no longer on the board
            active_darts = self.input_handler.get_active_darts()
            active_indices = {idx for idx, _, _ in active_darts}
            for i in range(12):
                if i not in active_indices:
                    self.dart_fired_lock[i] = False
        else:
            pass

    def _handle_special_bullet_hit(self, color_index: int) -> None:
        """Handle when a special bullet is hit - create 3 animated splashes of the hitting color."""
        # Play special bullet hit sound
        self.sound_manager.play_special_bullet_hit()
        # Trigger screen flash effect
        self.trigger_screen_flash("SPECIAL BULLET")
        # Deactivate the bullet
        self.special_bullet.active = False

        # Create 3 animated splashes of the hitting color with staggered timing
        for i in range(SPECIAL_BULLET_SPLASH_COUNT):
            # Random position within playfield
            x = random.randint(0, PLAYFIELD_HEIGHT - SPLASH_GRID_SIZE)
            y = random.randint(0, PLAYFIELD_HEIGHT - SPLASH_GRID_SIZE)
            # Each splash has a delay based on its index
            delay = i * SPECIAL_BULLET_SPLASH_DELAY
            animated_splash = AnimatedSplash(
                x, y, color_index, self.SPLASH_GRIDS, delay
            )
            self.animated_splashes.append(animated_splash)

    def _handle_explosive_bullet_hit(self, color_index: int) -> None:
        """Handle when an explosive bullet is hit - create a big splash at the hit location."""
        # Play explosive hit sound
        self.sound_manager.play_explosive_hit()
        # Trigger screen flash effect
        self.trigger_screen_flash("EXPLOSIVE BULLET")
        # Deactivate the bullet
        self.special_bullet.active = False

        # Create a big splash at the bullet location
        bullet_x = self.special_bullet.x
        bullet_y = self.special_bullet.y

        # Apply a big splash (twice the normal size) at the bullet location
        self._apply_big_splash(bullet_x, bullet_y, color_index)

    def _apply_big_splash(self, x: int, y: int, color_index: int) -> None:
        """Apply a big splash (2x2 pattern) centered around the given location."""
        # Create a 2x2 explosion pattern centered around the bullet
        # The bullet position (x, y) is the center of the bullet circle
        # We need to create a 2x2 grid centered around this point
        # The bullet should be at the center of the 2x2 grid
        # Each splash is SPLASH_GRID_SIZE, so for a 2x2 grid centered on the bullet:
        # We need to offset by full grid sizes from the bullet position
        offsets = [
            (-SPLASH_GRID_SIZE, -SPLASH_GRID_SIZE),  # Top-left
            (0, -SPLASH_GRID_SIZE),  # Top-right
            (-SPLASH_GRID_SIZE, 0),  # Bottom-left
            (0, 0),  # Bottom-right (at bullet)
        ]

        for offset_x, offset_y in offsets:
            splash_x = max(0, min(PLAYFIELD_HEIGHT - SPLASH_GRID_SIZE, x + offset_x))
            splash_y = max(0, min(PLAYFIELD_HEIGHT - SPLASH_GRID_SIZE, y + offset_y))
            self.model.apply_splash(splash_x, splash_y, color_index, self.SPLASH_GRIDS)

    def _handle_dart_hit(self, dart_index: int, x: int, y: int) -> None:
        """Centralized handler for processing a single dart's hit logic."""
        # Early exit if dart is not present (most common case)
        if not ((0 <= x < DISPLAY_WIDTH) and (0 <= y < PLAYFIELD_HEIGHT)):
            # Release lock when dart leaves the board
            self.dart_fired_lock[dart_index] = False
            return
        print(f"dart_index: {dart_index}, x: {x}, y: {y}")

        # If we've already fired for this dart, skip until it disappears
        if self.dart_fired_lock[dart_index]:
            return

        # Check for special bullet hit first
        special_bullet_hit = False
        if self.special_bullet.active:
            # Use squared distance to avoid expensive sqrt calculation
            dx = x - self.special_bullet.x
            dy = y - self.special_bullet.y
            distance_squared = dx * dx + dy * dy
            radius_squared = self.special_bullet.radius * self.special_bullet.radius
            if distance_squared <= radius_squared:
                # Map by position within the 4-color sequence
                color_index = DART_TO_COLOR_INDEX[dart_index % 4]
                if self.special_bullet.bullet_type == "explosive":
                    self._handle_explosive_bullet_hit(color_index)
                else:
                    self._handle_special_bullet_hit(color_index)
                special_bullet_hit = True

        # Check bomb hit next
        bomb_hit = False
        if self.bomb.active and not special_bullet_hit:
            dxb = x - self.bomb.x
            dyb = y - self.bomb.y
            if dxb * dxb + dyb * dyb <= self.bomb.radius * self.bomb.radius:
                # Determine player's color from dart index
                # Map by position within the 4-color sequence
                player_color_index = DART_TO_COLOR_INDEX[dart_index % 4]
                if player_color_index == self.bomb.owner_color_index:
                    # Correct player: place 6 random splashes, then deactivate
                    for _ in range(6):
                        rx = random.randint(0, PLAYFIELD_HEIGHT - SPLASH_GRID_SIZE)
                        ry = random.randint(0, PLAYFIELD_HEIGHT - SPLASH_GRID_SIZE)
                        self.model.apply_splash(
                            rx, ry, player_color_index, self.SPLASH_GRIDS
                        )
                    self.bomb.active = False
                else:
                    # Wrong player: simply disappear
                    self.bomb.active = False
                bomb_hit = True

        # Process normal board hit if no special bullet was hit
        if not special_bullet_hit and not bomb_hit:
            # Map by position within the 4-color sequence
            color_index = DART_TO_COLOR_INDEX[dart_index % 4]

            self.sound_manager.play_hit_sound(color_index)
            self.model.apply_splash(x - 15, y - 15, color_index, self.SPLASH_GRIDS)

        # Engage lock so we don't double count until movement/off-board
        self.dart_fired_lock[dart_index] = True

    def render(self) -> None:
        """Render the game."""
        overlay_text = None
        if self.state == GameState.START:
            overlay_text = "Press A to Start"
        elif self.state == GameState.PAUSED:
            overlay_text = "Paused (3). B=Reset"

        # Pass screen flash information to renderer
        screen_flash_info = None
        if self.screen_flash_active:
            screen_flash_info = {
                "active": True,
                "bullet_type": self.screen_flash_bullet_type,
                "time_remaining": self.screen_flash_time_remaining,
                "duration": SCREEN_FLASH_DURATION,
            }

        # Pass summary information to renderer
        summary_info = None
        if self.state == GameState.SUMMARY:
            # Find winning player
            winner_index = max(range(4), key=lambda i: self.model.scores[i])
            total = PLAYFIELD_HEIGHT * PLAYFIELD_HEIGHT
            winner_percentage = math.ceil(self.model.scores[winner_index] * 100 / total)
            summary_info = {
                "winner_index": winner_index,
                "winner_percentage": winner_percentage,
            }

        self.renderer.render(
            self.screen,
            self.model,
            self.special_bullet,
            self.animated_splashes,
            overlay_text,
            screen_flash_info,
            self.bomb,
            self.game_elapsed_time,
            summary_info,
        )
        pygame.display.flip()

        self.engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
        )

    def run(self) -> None:
        """Main game loop."""
        while self.running:
            self.handle_events()
            self.update()
            self.render()
            self.clock.tick(TARGET_FPS)

        # Clean up sound resources
        self.sound_manager.cleanup()
        pygame.quit()

    # Backwards compatibility
    def start(self) -> None:
        """Backwards compatibility method."""
        self.run()

    def Start(self) -> None:  # noqa: N802
        """Backwards compatibility method."""
        self.run()
