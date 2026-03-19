import pygame
import math
import random
import os
from constants import *
from animation_config import *

DIRNAME = os.path.dirname(os.path.abspath(__file__))


class Bullet:
    def __init__(self, target_x, target_y, on_mark=False):
        # Flag to track if this bullet should damage boss when reaching target
        self.on_mark = on_mark

        # Store target position (original click coordinates)
        self.target_x = target_x
        self.target_y = target_y

        # Randomly select one of the four color types as a string
        self.color = random.choice(["blu", "gre", "red", "yel"])

        # Set animation state immediately
        self.state = BULLET_STATE_HIT if self.on_mark else BULLET_STATE_MISS
        self.current_frame = 0
        self.animation_timer = pygame.time.get_ticks()

        # Track if hit has been registered to prevent multiple hits
        self.hit_registered = False
        # Track if animation is complete for hit bullets
        self.hit_animation_complete = False

        # Load animation frames
        self._load_animation_frames()

        # Initialize position (will be set properly when drawing)
        # This is the position where the animation will be anchored
        self.x = 0
        self.y = 0

        self.active = True

    def _load_animation_frames(self):
        """Load animation frames for this bullet based on its color."""
        # Create necessary directories if they don't exist
        os.makedirs("assets/bullet/hit", exist_ok=True)
        os.makedirs("assets/bullet/miss", exist_ok=True)

        # Initialize animation frame dictionaries
        self.hit_frames = []
        self.miss_frames = []

        # Load hit animation frames (5 frames)
        for i in range(1, 6):
            try:
                frame_path = os.path.join(
                    DIRNAME, f"assets/bullet/hit/{self.color}{i}.png"
                )
                if os.path.exists(frame_path):
                    frame = pygame.image.load(frame_path).convert_alpha()
                    self.hit_frames.append(frame)
                else:
                    print(f"Warning: Missing hit frame {frame_path}")
            except pygame.error as e:
                print(f"Error loading hit frame {i}: {e}")

        # Load miss animation frames (3 frames)
        for i in range(1, 4):
            try:
                frame_path = os.path.join(
                    DIRNAME, f"assets/bullet/miss/{self.color}{i}.png"
                )
                if os.path.exists(frame_path):
                    frame = pygame.image.load(frame_path).convert_alpha()
                    self.miss_frames.append(frame)
                else:
                    print(f"Warning: Missing miss frame {frame_path}")
            except pygame.error as e:
                print(f"Error loading miss frame {i}: {e}")

    def update(self):
        current_time = pygame.time.get_ticks()

        # Track if animation just completed this frame
        animation_just_completed = False

        # Update animation frame based on timer
        if current_time - self.animation_timer >= BULLET_ANIMATION_SPEED:
            self.animation_timer = current_time
            self.current_frame += 1

            # Check if animation is complete
            max_frames = (
                len(self.hit_frames)
                if self.state == BULLET_STATE_HIT
                else len(self.miss_frames)
            )

            # Check if the animation just completed on this frame
            if self.current_frame >= max_frames:
                if self.state == BULLET_STATE_HIT and not self.hit_animation_complete:
                    self.hit_animation_complete = True
                    animation_just_completed = True
                self.active = False

        # Return True only if this is a hit bullet and its animation just completed
        return self.state == BULLET_STATE_HIT and animation_just_completed

    def draw(self, surface):
        # Draw the current animation frame
        if (
            self.state == BULLET_STATE_HIT
            and self.hit_frames
            and self.current_frame < len(self.hit_frames)
        ):
            frame = self.hit_frames[self.current_frame]

            # Position the frame so point (16,12) of the image is at the click position
            # This means the image's rect.topleft should be at (target_x - 16, target_y - 12)
            rect = frame.get_rect(topleft=(self.target_x - 16, self.target_y - 12))
            surface.blit(frame, rect)

        elif (
            self.state == BULLET_STATE_MISS
            and self.miss_frames
            and self.current_frame < len(self.miss_frames)
        ):
            frame = self.miss_frames[self.current_frame]

            # Position the frame so point (16,0) of the image is at (target_x, 0)
            rect = frame.get_rect(topleft=(self.target_x - 16, 0))
            surface.blit(frame, rect)


class Boss:
    def __init__(self, level=0, entering=True):
        self.diameter = 128  # This was incorrectly named radius before
        self.radius = self.diameter // 2  # Actual radius is half the diameter
        self.x = WIDTH // 2

        # Position based on whether boss is entering or not
        if entering:
            self.y = -self.diameter // 2  # Start off-screen
        else:
            self.y = BOSS_START_Y - self.diameter // 2  # Start at normal position

        self.entering = entering
        self.exiting = False
        self.exit_progress = 0.0  # Track explosion animation progress
        self.explosion_sound_played = False  # Track if explosion sound has been played
        self.move_speed = BOSS_ENTRANCE_SPEED  # Speed for entering/exiting
        self.target_y = (
            BOSS_START_Y - self.diameter // 2
        )  # Target y position when entering

        # Get level configuration
        self.level = min(level, len(LEVELS) - 1)
        level_config = LEVELS[self.level]
        self.descent_speed = level_config["boss_descent_speed"]
        self.hp = level_config["boss_hp"]
        self.max_hp = level_config["boss_hp"]
        self.descent_timer = 0
        self.descent_interval = level_config["boss_descent_interval"]

        # HP bar animation
        self.display_hp = 0  # Start with empty HP bar
        self.hp_animation_active = entering  # Only animate when entering
        self.hp_animation_speed = BOSS_HP_ANIMATION_SPEED
        self.hp_decrease_active = False  # Animation flag for decreasing HP
        self.hp_decrease_speed = BOSS_HP_DECREASE_SPEED

        # Load boss image and explosion frames
        self.load_image()

        # Load explosion sound
        try:
            self.explosion_sound = pygame.mixer.Sound(
                os.path.join(DIRNAME, "sounds/bossexp.mp3")
            )
        except:
            print("Warning: Could not load bossexp.mp3")
            self.explosion_sound = None

    def load_image(self):
        """Load the boss image and explosion frames."""
        # Ensure the directory exists
        os.makedirs("assets/boss", exist_ok=True)

        # Load boss image
        boss_image_path = os.path.join(DIRNAME, f"assets/boss/boss{self.level + 1}.png")
        try:
            self.image = pygame.image.load(boss_image_path).convert_alpha()
            # Scale the image to match the boss's diameter
            self.image = pygame.transform.scale(
                self.image, (self.diameter, self.diameter)
            )
        except:
            print(f"Warning: Could not load boss image from {boss_image_path}")
            self.image = None

        # Load explosion frames
        self.explosion_frames = []
        for i in range(1, 5):
            try:
                explosion_path = os.path.join(
                    DIRNAME, f"assets/boss/boss{self.level + 1}boom{i}.png"
                )
                frame = pygame.image.load(explosion_path).convert_alpha()
                # Scale explosion frame to match boss diameter
                frame = pygame.transform.scale(frame, (self.diameter, self.diameter))
                self.explosion_frames.append(frame)
            except:
                print(f"Warning: Could not load explosion frame {i}")
                continue

        # If no explosion frames loaded, create a simple red circle as fallback
        if not self.explosion_frames:
            surface = pygame.Surface((self.diameter, self.diameter), pygame.SRCALPHA)
            pygame.draw.circle(
                surface,
                (255, 0, 0),
                (self.diameter // 2, self.diameter // 2),
                self.diameter // 2,
            )
            self.explosion_frames = [surface]

    def update(self):
        if self.entering:
            # Move down to target position
            if self.y < self.target_y:
                self.y += self.move_speed
            else:
                self.entering = False

            # Animate HP bar growing while entering
            if self.hp_animation_active and self.display_hp < self.hp:
                self.display_hp += self.hp_animation_speed
                if self.display_hp > self.hp:
                    self.display_hp = self.hp
                    self.hp_animation_active = False
        elif self.exiting:
            # Update exit progress (0.0 to 1.0) for explosion animation
            if (
                not self.explosion_sound_played
                and hasattr(self, "explosion_sound")
                and self.explosion_sound
            ):
                self.explosion_sound.play()
                self.explosion_sound_played = True

            self.exit_progress = min(
                1.0, self.exit_progress + 0.02
            )  # Slower explosion animation (was 0.1)

            # Continue HP animation while exiting
            if self.hp_decrease_active and abs(self.display_hp - self.hp) > 0.1:
                self.display_hp -= self.hp_decrease_speed
                if self.display_hp < self.hp:
                    self.display_hp = self.hp
                    self.hp_decrease_active = False
            else:
                # Force animation to complete when exiting
                self.display_hp = self.hp
                self.hp_decrease_active = False
                self.hp_animation_active = False

            # Return True when explosion animation is complete
            return self.exit_progress >= 1.0
        else:
            # Normal gameplay update
            # Animate HP bar decreasing if needed
            if self.hp_decrease_active and abs(self.display_hp - self.hp) > 0.1:
                self.display_hp -= self.hp_decrease_speed
                if self.display_hp < self.hp:
                    self.display_hp = self.hp
                    self.hp_decrease_active = False
            else:
                # Ensure display_hp matches actual hp when animation is done
                self.display_hp = self.hp
                self.hp_decrease_active = False

            # Move down based on level configuration
            current_time = pygame.time.get_ticks()
            if current_time - self.descent_timer >= self.descent_interval:
                self.y += self.descent_speed
                self.descent_timer = current_time

        # Return False when boss is still on screen
        return False

    def start_exit(self):
        """Start the exit animation."""
        self.exiting = True
        self.move_speed = BOSS_EXIT_SPEED
        self.exit_progress = 0.0  # Reset exit progress when starting exit

    def take_damage(self):
        self.hp -= 1
        self.hp_decrease_active = True  # Start the HP decrease animation
        return self.hp <= 0  # Return True if boss is defeated

    def draw(self, screen):
        """Draw the boss or its explosion animation."""
        if self.exiting:
            # Draw explosion animation
            if self.explosion_frames:
                current_frame = min(
                    int(self.exit_progress * len(self.explosion_frames)),
                    len(self.explosion_frames) - 1,
                )
                frame = self.explosion_frames[current_frame]
                screen.blit(
                    frame, (self.x - self.diameter // 2, self.y - self.diameter // 2)
                )
        else:
            # Draw normal boss image
            if self.image:
                screen.blit(
                    self.image,
                    (self.x - self.diameter // 2, self.y - self.diameter // 2),
                )
            else:
                # Fallback to red circle if image not loaded
                pygame.draw.circle(
                    screen, (255, 0, 0), (int(self.x), int(self.y)), self.diameter // 2
                )

    def draw_hp_bar(self, surface):
        # Draw HP bar at the bottom of the screen
        hp_bar_width = WIDTH // 2  # Half width of the screen
        hp_bar_height = 16
        hp_bar_x = 0
        hp_bar_y = STAGE_HEIGHT  # Position at y=128

        # Background of HP bar (red)
        pygame.draw.rect(
            surface, RED, (hp_bar_x, hp_bar_y, hp_bar_width, hp_bar_height)
        )

        # Foreground of HP bar (green, proportional to animated health)
        health_percentage = self.display_hp / self.max_hp
        current_hp_width = int(hp_bar_width * health_percentage)
        pygame.draw.rect(
            surface, GREEN, (hp_bar_x, hp_bar_y, current_hp_width, hp_bar_height)
        )

    def animations_complete(self):
        """Return True if all animations are complete."""
        # Check if HP animations are still running
        hp_animating = self.hp_animation_active or self.hp_decrease_active
        return not hp_animating


class Mark:
    def __init__(self):
        self.width = MARK_SIZE
        self.height = MARK_SIZE

        # Animation states
        self.STATE_APPEARING = "appearing"
        self.STATE_ACTIVE = "active"
        self.STATE_DISAPPEARING = "disappearing"
        self.state = self.STATE_APPEARING

        # Animation variables
        self.current_frame = 0
        self.total_frames = MARK_TOTAL_FRAMES
        self.animation_timer = 0
        self.animation_speed = MARK_ANIMATION_SPEED

        # Initialize position to center (will be updated by relocate)
        self.x = WIDTH // 2 - self.width // 2
        self.y = (STAGE_HEIGHT - self.height) // 2
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)

        # Initialize empty lists for frames
        self.appear_frames = []
        self.disappear_frames = []

        # Load mark images
        self.load_images()

        # Set initial random position
        self.relocate()

    def load_images(self):
        """Load all mark animation images."""
        import os

        # Ensure the directory exists
        os.makedirs("assets/mark", exist_ok=True)

        try:
            # Load appear frames (0 to 3)
            for i in range(4):
                frame_path = os.path.join(DIRNAME, f"assets/mark/blu{i}.png")
                if os.path.exists(frame_path):
                    frame = pygame.image.load(frame_path).convert_alpha()
                    self.appear_frames.append(frame)
                else:
                    print(f"Warning: Missing appear frame {frame_path}")

            # Create disappear frames (reverse of appear frames)
            self.disappear_frames = self.appear_frames[::-1]

            # Set initial image size from first frame
            if self.appear_frames:
                self.width = self.appear_frames[0].get_width()
                self.height = self.appear_frames[0].get_height()
                self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
            else:
                # Create a fallback surface if no frames were loaded
                self.appear_frames = [
                    pygame.Surface((self.width, self.height), pygame.SRCALPHA)
                ]
                pygame.draw.rect(
                    self.appear_frames[0], WHITE, (0, 0, self.width, self.height)
                )
                self.disappear_frames = self.appear_frames

        except pygame.error as e:
            print(f"Error loading mark frames: {e}")
            # Create a fallback surface if images cannot be loaded
            self.appear_frames = [
                pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            ]
            pygame.draw.rect(
                self.appear_frames[0], WHITE, (0, 0, self.width, self.height)
            )
            self.disappear_frames = self.appear_frames

    def reset_for_new_level(self):
        # Reset position and animation state
        self.relocate()
        self.state = self.STATE_APPEARING
        self.current_frame = 0
        self.animation_timer = pygame.time.get_ticks()

    def relocate(self, boss=None):
        """Relocate the mark to a new position within the specified area."""
        # Define the valid area (allowing placement at the edges)
        min_x = 0  # Left boundary
        max_x = 128 - 63  # Right boundary
        min_y = 0  # Top boundary
        max_y = 128 - 63  # Bottom boundary

        # If boss exists, use its bottom as the maximum y position
        if boss:
            max_y = min(max_y, boss.y + boss.diameter)

        # Generate random position within the valid area
        new_x = random.randint(min_x, max_x)
        new_y = random.randint(min_y, max_y)

        # Update position
        self.x = new_x
        self.y = new_y
        self.rect.x = self.x
        self.rect.y = self.y

    def hit(self, boss):
        """Mark was hit by a bullet."""
        if self.state == self.STATE_ACTIVE:
            self.state = self.STATE_DISAPPEARING
            self.current_frame = 0
            self.animation_timer = pygame.time.get_ticks()
            return True
        return False

    def update(self, boss):
        current_time = pygame.time.get_ticks()

        if self.state == self.STATE_APPEARING:
            # Update animation frame
            if current_time - self.animation_timer >= self.animation_speed:
                self.animation_timer = current_time
                self.current_frame += 1

                if self.current_frame >= len(self.appear_frames):
                    self.state = self.STATE_ACTIVE
                    self.current_frame = len(self.appear_frames) - 1

        elif self.state == self.STATE_DISAPPEARING:
            # Update animation frame
            if current_time - self.animation_timer >= self.animation_speed:
                self.animation_timer = current_time
                self.current_frame += 1

                if self.current_frame >= len(self.disappear_frames):
                    # Relocate and start appearing again
                    self.relocate(boss)
                    self.state = self.STATE_APPEARING
                    self.current_frame = 0
                    self.animation_timer = current_time

        # For backward compatibility
        return False

    def draw(self, surface):
        # Draw the current animation frame
        if not self.appear_frames:  # Safety check
            return

        if self.state == self.STATE_APPEARING:
            if self.current_frame < len(self.appear_frames):
                surface.blit(self.appear_frames[self.current_frame], (self.x, self.y))
        elif self.state == self.STATE_DISAPPEARING:
            if self.current_frame < len(self.disappear_frames):
                surface.blit(
                    self.disappear_frames[self.current_frame], (self.x, self.y)
                )
        else:  # STATE_ACTIVE
            surface.blit(self.appear_frames[-1], (self.x, self.y))
