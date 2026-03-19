import os
import pygame
import sys
import random
import machine

# Import game modules
from enum import Enum, auto
from cube import Cube
from board import Board

# Import constants
from constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    CUBE_SIZE,
    BOARD_WIDTH,
    BOARD_HEIGHT,
    NUM_COLUMNS,
    FPS,
    COLORS,
    START_LOOP_MUSIC,
    GAME_LOOP_MUSIC,
    CLICK_SOUND,
    BUBBLE_APPEAR_SOUND,
    OPENING_IMAGES_DIR,
    WAITING_IMAGES_DIR,
    ENTERING_IMAGES_DIR,
)


# Game states as an enum for better type checking and consistency
class GameState(Enum):
    OPENING = auto()
    ENTERING = auto()
    PLAYING = auto()


class AnimationManager:
    """Manages image sequences and animations"""

    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height

        # Animation sequences
        self.opening_images = []
        self.waiting_images = []
        self.entering_images = []

        # Animation control
        self.current_op_image = 0
        self.current_waiting_image = 0
        self.current_entering_image = 0

        self.last_op_image_time = 0
        self.last_waiting_image_time = 0
        self.last_entering_image_time = 0

        # Animation speeds
        self.op_image_duration = 150  # milliseconds between frames
        self.waiting_image_duration = 100  # milliseconds between waiting frames
        self.entering_image_duration = 100  # milliseconds between entering frames

        # State tracking
        self.opening_complete = False

    def load_images(self):
        """Load all animation sequences"""
        try:
            # Load opening sequence (OP1.png to OP15.png)
            for i in range(1, 16):
                image_path = os.path.join(OPENING_IMAGES_DIR, f"OP{i}.png")
                image = pygame.image.load(image_path)
                self.opening_images.append(image)

            # Load waiting animation (rolling1.png to rolling6.png)
            for i in range(1, 7):
                image_path = os.path.join(WAITING_IMAGES_DIR, f"rolling{i}.png")
                image = pygame.image.load(image_path)
                self.waiting_images.append(image)

            # Load entering animation (select1.png to select13.png)
            for i in range(1, 14):
                image_path = os.path.join(ENTERING_IMAGES_DIR, f"select{i}.png")
                image = pygame.image.load(image_path)
                self.entering_images.append(image)

            # Initialize timers
            self.last_op_image_time = pygame.time.get_ticks()
            self.last_waiting_image_time = pygame.time.get_ticks()
            self.last_entering_image_time = pygame.time.get_ticks()

            return True
        except pygame.error as e:
            print(f"Unable to load animation images: {e}")
            return False

    def update_opening_animation(self):
        """Update opening animation sequence"""
        current_time = pygame.time.get_ticks()

        if not self.opening_complete:
            if current_time - self.last_op_image_time >= self.op_image_duration:
                if self.current_op_image < len(self.opening_images) - 1:
                    self.current_op_image += 1
                    self.last_op_image_time = current_time
                else:
                    # We've reached the last opening image, switch to waiting animation
                    self.opening_complete = True
                    self.last_waiting_image_time = current_time
        else:
            # Update waiting animation
            if (
                current_time - self.last_waiting_image_time
                >= self.waiting_image_duration
            ):
                # Loop through waiting images
                self.current_waiting_image = (self.current_waiting_image + 1) % len(
                    self.waiting_images
                )
                self.last_waiting_image_time = current_time

    def update_entering_animation(self):
        """Update entering animation sequence, returns True when complete"""
        current_time = pygame.time.get_ticks()

        if current_time - self.last_entering_image_time >= self.entering_image_duration:
            if self.current_entering_image < len(self.entering_images) - 1:
                self.current_entering_image += 1
                self.last_entering_image_time = current_time
                return False
            else:
                return True  # Animation complete

        return False

    def render_opening(self, screen):
        """Render current opening or waiting image"""
        if not self.opening_complete and self.opening_images:
            if 0 <= self.current_op_image < len(self.opening_images):
                screen.blit(self.opening_images[self.current_op_image], (0, 0))
        elif self.opening_complete and self.waiting_images:
            if 0 <= self.current_waiting_image < len(self.waiting_images):
                screen.blit(self.waiting_images[self.current_waiting_image], (0, 0))

    def render_entering(self, screen):
        """Render current entering image"""
        if 0 <= self.current_entering_image < len(self.entering_images):
            screen.blit(self.entering_images[self.current_entering_image], (0, 0))


class CubeCrush:
    def __init__(self):
        self.screen = None
        self.running = False
        self.board = None
        self.clock = None
        self.machine = machine.Machine(SCREEN_WIDTH, SCREEN_HEIGHT)
        # Game state
        self.game_state = GameState.OPENING

        # Animation manager
        self.animations = AnimationManager(SCREEN_WIDTH, SCREEN_HEIGHT)

        # Button state tracking for edge detection
        self.previous_buttons = {}

    def initialize(self):
        """Initialize pygame and set up the display"""
        pygame.init()

        # Initialize audio mixer
        try:
            pygame.mixer.init()
        except pygame.error as e:
            print(f"Unable to initialize audio mixer: {e}")

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Cube Crush")

        # Load and play the start loop music
        try:
            pygame.mixer.music.load(START_LOOP_MUSIC)
            pygame.mixer.music.play(-1)  # -1 means loop indefinitely
        except pygame.error as e:
            print(f"Unable to load or play start loop music: {e}")

        # Load animation sequences
        if not self.animations.load_images():
            # Skip to gameplay if images can't be loaded
            self.game_state = GameState.PLAYING
            # Stop the start music since we're entering the game
            try:
                pygame.mixer.music.stop()
            except pygame.error as e:
                print(f"Unable to stop start loop music: {e}")

        # Initialize game board (only create it once)
        self.board = Board(
            width=BOARD_WIDTH,
            height=BOARD_HEIGHT,
            x=4,
            y=0,
            colors=COLORS,
        )

        # Initialize clock
        self.clock = pygame.time.Clock()

    def handle_events(self):
        """Process user input and events"""
        for event in pygame.event.get([pygame.QUIT]):
            if event.type == pygame.QUIT:
                self.running = False
                return

        # Process button inputs with edge detection
        try:
            current_buttons = self.machine.dartsnut.get_buttons()
            if isinstance(current_buttons, dict):
                # Check for btn_a press during OPENING state
                if self.game_state == GameState.OPENING:
                    btn_a_pressed = current_buttons.get("btn_a", False)
                    prev_btn_a_pressed = self.previous_buttons.get("btn_a", False)
                    # Detect rising edge (False -> True)
                    if btn_a_pressed and not prev_btn_a_pressed:
                        # Start entering animation when user presses 'a' during opening
                        self.game_state = GameState.ENTERING
                        try:
                            pygame.mixer.Sound(CLICK_SOUND).play()  # Play click sound
                            pygame.mixer.music.stop()  # Stop the start loop music
                        except pygame.error as e:
                            print(f"Unable to play click sound: {e}")
                        self.animations.last_entering_image_time = (
                            pygame.time.get_ticks()
                        )
                        self.animations.current_entering_image = 0
                # Update previous button states
                self.previous_buttons = current_buttons.copy()
        except (AttributeError, NameError):
            # Dartsnut engine or get_buttons() not available
            pass

        hit = self.machine.get_hit()
        if hit:
            color, pos = hit
            if self.game_state == GameState.OPENING:
                # Start entering animation when user clicks during opening
                self.game_state = GameState.ENTERING
                try:
                    pygame.mixer.Sound(CLICK_SOUND).play()  # Play click sound
                    pygame.mixer.music.stop()  # Stop the start loop music
                except pygame.error as e:
                    print(f"Unable to play click sound: {e}")
                self.animations.last_entering_image_time = pygame.time.get_ticks()
                self.animations.current_entering_image = 0
            elif self.game_state == GameState.PLAYING:
                if color == "gre":
                    self.board.handle_click(pos, 4)
                elif color == "yel":
                    self.board.handle_click(pos, 2)
                elif color == "blu":
                    self.board.handle_click(pos, 1)
                elif color == "red":
                    self.board.handle_click(pos, 3)

    def update(self):
        """Update game state"""
        if self.game_state == GameState.OPENING:
            # Update opening/waiting animations
            self.animations.update_opening_animation()

        elif self.game_state == GameState.ENTERING:
            # Update entering animations
            if self.animations.update_entering_animation():
                # When entering animation completes, move to gameplay
                self.game_state = GameState.PLAYING

            try:
                # Play bubble appear sound when bubbles are appearing
                pygame.mixer.Sound(BUBBLE_APPEAR_SOUND).play()

                # Start the gameplay music
                pygame.mixer.music.load(GAME_LOOP_MUSIC)
                pygame.mixer.music.play(-1)  # -1 means loop indefinitely
            except pygame.error as e:
                print(f"Unable to play bubble appear sound: {e}")

        elif self.game_state == GameState.PLAYING:
            # Update gameplay
            self.board.update()

    def render(self):
        """Draw the game state to the screen"""
        self.screen.fill((0, 0, 0))

        if self.game_state == GameState.OPENING:
            self.animations.render_opening(self.screen)

        elif self.game_state == GameState.ENTERING:
            self.animations.render_entering(self.screen)

        elif self.game_state == GameState.PLAYING:
            # Display game board
            self.board.render(self.screen)

            for player in self.board.players:
                if player.points > 0:
                    x = 16
                    if player.player_id % 2 == 0:
                        x = 48
                    y = BOARD_HEIGHT + 12
                    if player.player_id > 2:
                        y = SCREEN_HEIGHT - 8
                    player.render(self.screen, x, y)

        pygame.display.flip()

    def run(self):
        """Main game loop"""
        self.running = True
        while self.running:
            self.handle_events()
            self.update()
            self.render()
            self.machine.update_frame_buffer(self.screen)
            self.clock.tick(FPS)

    def cleanup(self):
        """Clean up resources"""
        try:
            pygame.mixer.music.stop()  # Stop any playing music
            pygame.mixer.quit()  # Clean up the mixer
        except pygame.error as e:
            print(f"Unable to clean up resources: {e}")
        pygame.quit()
        sys.exit()


def main():
    game = CubeCrush()
    game.initialize()
    game.run()
    game.cleanup()


if __name__ == "__main__":
    main()
