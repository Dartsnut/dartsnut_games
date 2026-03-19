import os
import random
from typing import List, Tuple

import pygame

from settings import SPRITE_TILE, BOSS_DEAD_IMAGE, BOSS_ALIVE_IMAGE


class BadGuy(pygame.sprite.Sprite):
    def __init__(
        self,
        dead_sheet: pygame.Surface,
        alive_sheet: pygame.Surface,
        hurt_sheet: pygame.Surface = None,
        stage_manager=None,
        game_instance=None,
        movement_speed: float = 0.5,
    ):
        super().__init__()
        self.dead_frames: List[pygame.Surface] = self._slice_sheet(dead_sheet)
        self.alive_frames: List[pygame.Surface] = self._slice_sheet(alive_sheet)
        self.hurt_frames: List[pygame.Surface] = (
            self._slice_sheet(hurt_sheet) if hurt_sheet else []
        )
        self.stage_manager = stage_manager
        self.game_instance = game_instance

        # Store movement speed for this enemy
        self.movement_speed: float = movement_speed

        self.state: int = 1  # -1: waiting, 0: dead, 1: alive
        self.frame_index: int = 0

        self.image: pygame.Surface = self.alive_frames[0]
        self.rect: pygame.Rect = self.image.get_rect()
        # Store the bottom center position for proper anchoring
        self.bottom_center_x: float = 0.0
        self.bottom_center_y: float = 0.0

        # Position tracking for smooth movement
        self.x: float = 0.0
        self.y: float = 0.0

        # Spawning delay for staggered appearance
        # All enemies start with a 1-second delay (30 frames at 30 FPS)
        # Each enemy will have an additional delay based on its index to ensure 1 per second
        self.spawn_delay = 30  # 1 second delay for all enemies

        # Wait time at spawn position before moving
        self.wait_timer = 0

        # Animation timing
        self.animation_timer = 0
        self.animation_speed = 6  # frames per animation frame (slower animation)

        # Debug visualization
        self.show_hit_zones = False

        # Slow effect state (for limb shots)
        self.slow_timer = 0  # Timer for slow effect (in frames)
        self.slow_duration = 150  # 5 seconds at 30 FPS
        self.is_slowed = False  # Whether enemy is currently slowed

        # Hurt animation state
        self.hurt_timer = 0  # Timer for hurt animation (in frames)
        self.hurt_duration = (
            12  # 0.4 seconds at 30 FPS (2 frames at 6 frames per animation frame)
        )
        self.is_hurt = False  # Whether enemy is currently showing hurt animation

        # Don't spawn initially - wait for proper spawning
        # self._randomize_spawn()  # Removed to prevent initial positioning

        # Store original frames for potential rescaling
        self._original_dead_frames = self.dead_frames.copy()
        self._original_alive_frames = self.alive_frames.copy()
        self._original_hurt_frames = self.hurt_frames.copy()

    def _slice_sheet(self, sheet: pygame.Surface) -> List[pygame.Surface]:
        frames: List[pygame.Surface] = []
        width, height = sheet.get_size()
        for i in range(width // SPRITE_TILE):
            frame = sheet.subsurface(
                pygame.Rect(i * SPRITE_TILE, 0, SPRITE_TILE, SPRITE_TILE)
            ).convert_alpha()
            frames.append(frame)
        return frames

    def _scale_frames(
        self, frames: List[pygame.Surface], scale_factor: float
    ) -> List[pygame.Surface]:
        """Scale all frames by the given factor."""
        if scale_factor == 1.0:
            return frames

        scaled_frames = []
        for frame in frames:
            original_size = frame.get_size()
            new_size = (
                int(original_size[0] * scale_factor),
                int(original_size[1] * scale_factor),
            )
            scaled_frame = pygame.transform.scale(frame, new_size)
            scaled_frames.append(scaled_frame)
        return scaled_frames

    def _update_rect_from_bottom_center(self) -> None:
        """Update the rect position based on bottom center coordinates."""
        self.rect.centerx = int(self.bottom_center_x)
        self.rect.bottom = int(self.bottom_center_y)

    def _apply_stage_scaling(self) -> None:
        """Apply scaling based on the current stage's enemy size setting."""
        if not self.stage_manager:
            return

        current_stage = self.stage_manager.get_current_stage()
        scale_factor = current_stage.enemy_size

        # Scale the frames
        self.dead_frames = self._scale_frames(self._original_dead_frames, scale_factor)
        self.alive_frames = self._scale_frames(
            self._original_alive_frames, scale_factor
        )
        self.hurt_frames = self._scale_frames(self._original_hurt_frames, scale_factor)

        # Update the current image and rect
        self.image = self.alive_frames[0]
        self.rect = self.image.get_rect()
        # Update rect position based on bottom center coordinates
        self._update_rect_from_bottom_center()

    def _randomize_spawn(self) -> None:
        """Randomize the spawn position of the enemy, avoiding overlaps."""
        if self.stage_manager:
            # Use stage-defined spawn points
            current_stage = self.stage_manager.get_current_stage()

            # Get multiple spawn candidates for better distribution
            candidates = current_stage.get_spawn_candidates(50)  # Increased from 30
            random.shuffle(candidates)  # Randomize order

            # Try each candidate until we find a valid position
            for x, y in candidates:
                self.bottom_center_x = float(x)
                self.bottom_center_y = float(y)
                self._update_rect_from_bottom_center()

                # Check for collisions with other enemies
                if not self._check_spawn_collision():
                    return  # Found a valid position

            # If no valid position found, try random positions as fallback
            for attempt in range(50):  # Increased from 20
                x, y = current_stage.get_random_enemy_spawn()
                self.bottom_center_x = float(x)
                self.bottom_center_y = float(y)
                self._update_rect_from_bottom_center()

                if not self._check_spawn_collision():
                    return

            # Try to find a position with reduced collision requirements
            print(
                f"Warning: No collision-free spawn found for enemy, using fallback positioning"
            )
            for attempt in range(20):
                x, y = current_stage.get_random_enemy_spawn()
                self.bottom_center_x = float(x)
                self.bottom_center_y = float(y)
                self._update_rect_from_bottom_center()

                # Use a more lenient collision check for fallback
                if self._check_spawn_collision_lenient():
                    return

            # Last resort: use the last position even if it collides
            # This prevents enemies from not spawning at all
            print(f"Warning: Using last resort spawn position (may overlap)")
        else:
            # Fallback to old hardcoded spawn points
            if random.randint(0, 1):
                self.bottom_center_x = float(random.randint(5, 40))
                self.bottom_center_y = 8.0
            else:
                self.bottom_center_x = float(random.randint(5, 80))
                self.bottom_center_y = float(random.randint(68, 75))
            self._update_rect_from_bottom_center()

    def _check_spawn_collision(self) -> bool:
        """Check if this enemy collides with any other enemy at spawn position."""
        if not self.game_instance:
            return False

        # Define minimum distance between enemies (in pixels) - scale with enemy size
        current_stage = (
            self.stage_manager.get_current_stage() if self.stage_manager else None
        )
        base_enemy_size = 16
        base_hostage_distance = 24

        if current_stage:
            scale_factor = current_stage.enemy_size
            min_enemy_distance = int(
                base_enemy_size * scale_factor * 1.5
            )  # Increased buffer
            min_hostage_distance = int(base_hostage_distance * scale_factor)
        else:
            min_enemy_distance = base_enemy_size * 1.5  # Increased buffer
            min_hostage_distance = base_hostage_distance

        # Check collision with other enemies (including waiting enemies)
        for enemy in self.game_instance.bad_guys:
            if enemy == self:  # Skip self
                continue

            # Check against all active enemies (waiting, moving, or dying)
            if (
                enemy.state >= 0
            ):  # Include waiting (0), moving (1), and dying (>=2) enemies
                # Calculate distance between this enemy and the other enemy
                dx = self.bottom_center_x - enemy.bottom_center_x
                dy = self.bottom_center_y - enemy.bottom_center_y
                distance = (dx * dx + dy * dy) ** 0.5

                if distance < min_enemy_distance:
                    return True  # Collision with enemy detected

        # Check distance from hostage
        if self.stage_manager:
            current_stage = self.stage_manager.get_current_stage()
            hostage_x, hostage_y = current_stage.get_random_hostage_spawn()

            dx = self.bottom_center_x - hostage_x
            dy = self.bottom_center_y - hostage_y
            distance = (dx * dx + dy * dy) ** 0.5

            if distance < min_hostage_distance:
                return True  # Too close to hostage

        return False  # No collision

    def _check_spawn_collision_lenient(self) -> bool:
        """Check for collision with more lenient requirements (fallback only)."""
        if not self.game_instance:
            return False

        # Use smaller minimum distance for fallback positioning
        current_stage = (
            self.stage_manager.get_current_stage() if self.stage_manager else None
        )
        base_enemy_size = 16

        if current_stage:
            scale_factor = current_stage.enemy_size
            min_enemy_distance = int(
                base_enemy_size * scale_factor * 0.8
            )  # Reduced buffer
        else:
            min_enemy_distance = int(base_enemy_size * 0.8)  # Reduced buffer

        # Check collision with other enemies (only moving enemies for lenient check)
        for enemy in self.game_instance.bad_guys:
            if enemy == self:  # Skip self
                continue

            # Only check against moving enemies for lenient collision
            if enemy.state == 1:  # Only moving enemies
                # Calculate distance between this enemy and the other enemy
                dx = self.bottom_center_x - enemy.bottom_center_x
                dy = self.bottom_center_y - enemy.bottom_center_y
                distance = (dx * dx + dy * dy) ** 0.5

                if distance < min_enemy_distance:
                    return True  # Collision with enemy detected

        return False  # No collision

    def apply_slow_effect(self) -> None:
        """Apply slow effect to the enemy for 5 seconds."""
        self.slow_timer = self.slow_duration
        self.is_slowed = True
        print(f"Enemy slowed for {self.slow_duration} frames")

        # Apply visual effect - make enemy slightly transparent when slowed
        if self.frame_index < len(self.alive_frames):
            # Create a semi-transparent version of the current frame
            slowed_image = self.alive_frames[self.frame_index].copy()
            slowed_image.set_alpha(150)  # Make it 60% opaque
            self.image = slowed_image

    def apply_hurt_animation(self) -> None:
        """Apply hurt animation to the enemy."""
        if not self.hurt_frames:
            return  # No hurt frames available

        self.hurt_timer = self.hurt_duration
        self.is_hurt = True
        print(f"Enemy hurt animation triggered for {self.hurt_duration} frames")

    def _move_towards_hostage(self) -> None:
        """Move the enemy towards the hostage position."""
        if not self.stage_manager or self.state != 1:
            return

        current_stage = self.stage_manager.get_current_stage()
        hostage_x, hostage_y = current_stage.get_random_hostage_spawn()

        # Calculate direction vector
        dx = hostage_x - self.bottom_center_x
        dy = hostage_y - self.bottom_center_y
        distance = (dx * dx + dy * dy) ** 0.5

        if distance > 0:
            # Normalize direction and apply speed (reduced by 50%)
            speed = self.movement_speed * 0.5

            # Apply slow effect if active (50% speed reduction)
            if self.is_slowed:
                speed *= 0.5  # Additional 50% reduction when slowed

            self.bottom_center_x += (dx / distance) * speed
            self.bottom_center_y += (dy / distance) * speed

            # Update rect position
            self._update_rect_from_bottom_center()

    def update(self) -> None:
        # Update slow effect timer
        if self.slow_timer > 0:
            self.slow_timer -= 1
            if self.slow_timer <= 0:
                self.is_slowed = False
                print("Enemy slow effect expired")
                # Restore normal appearance
                if self.frame_index < len(self.alive_frames):
                    self.image = self.alive_frames[self.frame_index]

        # Update hurt animation timer
        if self.hurt_timer > 0:
            self.hurt_timer -= 1
            if self.hurt_timer <= 0:
                self.is_hurt = False
                print("Enemy hurt animation expired")

        if self.state == 0:
            # Wait at spawn position
            if self.wait_timer > 0:
                self.wait_timer -= 1
                # Keep enemy stationary and animate with proper timing
                self.animation_timer += 1
                if self.animation_timer >= self.animation_speed:
                    self.animation_timer = 0
                    self.frame_index += 1
                    if self.frame_index >= len(self.alive_frames):
                        self.frame_index = 0
                if self.frame_index < len(self.alive_frames):
                    # Choose animation frames based on state
                    if self.is_hurt and self.hurt_frames:
                        # Use hurt animation frames
                        hurt_frame_index = min(
                            self.frame_index, len(self.hurt_frames) - 1
                        )
                        base_image = self.hurt_frames[hurt_frame_index]
                    else:
                        # Use normal alive frames
                        base_image = self.alive_frames[self.frame_index]

                    # Apply visual effects (slowing/fading)
                    if self.is_slowed:
                        # Apply slowed visual effect
                        slowed_image = base_image.copy()
                        slowed_image.set_alpha(150)  # Make it 60% opaque
                        self.image = slowed_image
                    else:
                        self.image = base_image
            else:
                # Wait time is over, start moving
                self.state = 1
        elif self.state == 1:
            # Move towards hostage
            self._move_towards_hostage()

            # Animate with proper timing
            self.animation_timer += 1
            if self.animation_timer >= self.animation_speed:
                self.animation_timer = 0
                self.frame_index += 1
                if self.frame_index >= len(self.alive_frames):
                    self.frame_index = 0
            if self.frame_index < len(self.alive_frames):
                # Choose animation frames based on state
                if self.is_hurt and self.hurt_frames:
                    # Use hurt animation frames
                    hurt_frame_index = min(self.frame_index, len(self.hurt_frames) - 1)
                    base_image = self.hurt_frames[hurt_frame_index]
                else:
                    # Use normal alive frames
                    base_image = self.alive_frames[self.frame_index]

                # Apply visual effects (slowing/fading)
                if self.is_slowed:
                    # Apply slowed visual effect
                    slowed_image = base_image.copy()
                    slowed_image.set_alpha(150)  # Make it 60% opaque
                    self.image = slowed_image
                else:
                    self.image = base_image
        else:
            # Dying state (state >= 2)
            # Animate death with proper timing
            self.animation_timer += 1
            if self.animation_timer >= self.animation_speed:
                self.animation_timer = 0
                self.frame_index += 1
                if self.frame_index >= len(self.dead_frames):
                    # Death animation complete - remove enemy permanently
                    print(f"Enemy death animation complete, removing from game")
                    self.kill()  # Remove from sprite group permanently
            if self.frame_index < len(self.dead_frames):
                self.image = self.dead_frames[self.frame_index]

    def hit_test(self, x: int, y: int) -> tuple[bool, str]:
        # Allow hitting enemies that are waiting (state 0) or moving (state 1)
        if self.state not in [0, 1]:
            return False, "none"

        # Calculate local coordinates relative to enemy position
        local_x = x - self.rect.left
        local_y = y - self.rect.top

        # Check if hit point is within enemy bounds
        if (
            0 <= local_x < self.image.get_width()
            and 0 <= local_y < self.image.get_height()
        ):
            # Check if the pixel at hit location is not transparent
            pixel = self.image.get_at((local_x, local_y))
            if pixel.a > 0:
                # Determine which body part was hit
                body_part = self._get_body_part(local_x, local_y)
                print(
                    f"Hit detected: {body_part} at local coordinates ({local_x}, {local_y})"
                )
                return True, body_part

        return False, "none"

    def _get_body_part(self, local_x: int, local_y: int) -> str:
        """Determine which body part was hit based on local coordinates."""
        sprite_width = self.image.get_width()
        sprite_height = self.image.get_height()

        # Find the bounding box of non-transparent pixels
        min_y, max_y, min_x, max_x = self._get_sprite_bounds()

        # Calculate relative positions within the visible sprite area
        visible_height = max_y - min_y
        visible_width = max_x - min_x

        # Head: top 20% of visible sprite
        head_height = int(visible_height * 0.2)
        head_end_y = min_y + head_height

        if local_y < head_end_y:
            return "head"

        # Body: rectangle below head, height 50% of visible sprite, width 50% of visible sprite, centered
        body_height = int(visible_height * 0.5)
        body_width = int(visible_width * 0.5)
        body_start_y = head_end_y
        body_end_y = body_start_y + body_height
        body_start_x = min_x + (visible_width - body_width) // 2
        body_end_x = body_start_x + body_width

        if (
            body_start_y <= local_y < body_end_y
            and body_start_x <= local_x < body_end_x
        ):
            return "body"

        # Everything else is limbs
        return "limbs"

    def _get_sprite_bounds(self) -> tuple:
        """Get the bounding box of non-transparent pixels in the sprite."""
        sprite_width = self.image.get_width()
        sprite_height = self.image.get_height()

        min_x = sprite_width
        max_x = 0
        min_y = sprite_height
        max_y = 0

        # Scan the sprite to find non-transparent pixels
        for y in range(sprite_height):
            for x in range(sprite_width):
                pixel = self.image.get_at((x, y))
                if pixel.a > 0:  # Non-transparent pixel
                    min_x = min(min_x, x)
                    max_x = max(max_x, x)
                    min_y = min(min_y, y)
                    max_y = max(max_y, y)

        # Ensure we have valid bounds
        if min_x >= max_x or min_y >= max_y:
            # Fallback to full sprite if no non-transparent pixels found
            return 0, sprite_height, 0, sprite_width

        return min_y, max_y, min_x, max_x

    def draw_hit_zones(self, screen: pygame.Surface) -> None:
        """Draw hit zone visualization for debugging."""
        if not self.show_hit_zones:
            return

        sprite_width = self.image.get_width()
        sprite_height = self.image.get_height()

        # Get the bounding box of non-transparent pixels
        min_y, max_y, min_x, max_x = self._get_sprite_bounds()

        # Calculate relative positions within the visible sprite area
        visible_height = max_y - min_y
        visible_width = max_x - min_x

        # Head zone: top 20% of visible sprite
        head_height = int(visible_height * 0.2)
        head_rect = pygame.Rect(
            self.rect.left + min_x, self.rect.top + min_y, visible_width, head_height
        )
        pygame.draw.rect(screen, (255, 0, 0), head_rect, 2)  # Red for head

        # Body zone: rectangle below head, height 50% of visible sprite, width 50% of visible sprite, centered
        body_height = int(visible_height * 0.5)
        body_width = int(visible_width * 0.5)
        body_start_y = self.rect.top + min_y + head_height
        body_start_x = self.rect.left + min_x + (visible_width - body_width) // 2
        body_rect = pygame.Rect(body_start_x, body_start_y, body_width, body_height)
        pygame.draw.rect(screen, (0, 255, 0), body_rect, 2)  # Green for body

        # Limbs zone: everything else
        # Draw outline around the visible sprite area to show limbs
        visible_rect = pygame.Rect(
            self.rect.left + min_x, self.rect.top + min_y, visible_width, visible_height
        )
        pygame.draw.rect(screen, (0, 0, 255), visible_rect, 2)  # Blue outline for limbs

    def kill_now(self) -> None:
        print(f"Enemy killed, setting to dying state")
        self.state = 2  # Set to dying state
        self.frame_index = 0
        # Notify game that an enemy was killed
        if self.game_instance:
            self.game_instance._on_enemy_killed()


class Boss(BadGuy):
    def __init__(self, stage_manager=None, game_instance=None):
        dead_sheet = pygame.image.load(BOSS_DEAD_IMAGE).convert_alpha()
        alive_sheet = pygame.image.load(BOSS_ALIVE_IMAGE).convert_alpha()
        # Try to load hurt sheet for boss (character 5)
        hurt_sheet = None
        try:
            hurt_path = os.path.join("Game Art", "5", "Hurt.png")
            if os.path.exists(hurt_path):
                hurt_sheet = pygame.image.load(hurt_path).convert_alpha()
        except:
            pass
        # Boss moves slower by default and is larger via stage scaling or own factor
        super().__init__(
            dead_sheet,
            alive_sheet,
            hurt_sheet,
            stage_manager,
            game_instance,
            movement_speed=0.35,
        )
        # Boss-specific tweaks
        self.animation_speed = 8
        # Spawn immediately when created (caller decides position/state)
        self.spawn_delay = 0
        # Health points
        self.max_hp: int = 10
        self.hp: int = 10
        # Free movement velocity (unit vector * speed)
        import random, math

        angle = random.random() * math.tau
        self.vx: float = math.cos(angle)
        self.vy: float = math.sin(angle)

    def apply_damage(self, amount: int) -> bool:
        """Apply damage to the boss. Returns True if boss dies."""
        if self.state not in [0, 1]:
            return False
        self.hp = max(0, self.hp - max(0, amount))
        if self.hp <= 0:
            self.kill_now()
            return True
        return False

    def _move_towards_hostage(self) -> None:
        """Override: Move freely within bounds (bounce), ignoring hostage."""
        if not self.game_instance or self.state != 1:
            return

        # Determine per-frame speed
        speed = max(0.4, self.movement_speed)
        if self.is_slowed:
            speed *= 0.5

        # Normalize velocity to unit vector and scale by speed
        import math, random

        mag = math.hypot(self.vx, self.vy)
        if mag == 0.0:
            # Reinitialize to random direction if zero
            angle = random.random() * math.tau
            self.vx = math.cos(angle)
            self.vy = math.sin(angle)
            mag = 1.0
        ux = self.vx / mag
        uy = self.vy / mag

        self.bottom_center_x += ux * speed
        self.bottom_center_y += uy * speed

        # Occasional random steering
        if random.random() < 0.02:
            jitter = (random.random() - 0.5) * 0.6
            angle = math.atan2(self.vy, self.vx) + jitter
            self.vx = math.cos(angle)
            self.vy = math.sin(angle)

        # Clamp within 128x128 gameplay area considering the visible (non-transparent) sprite bounds
        self._update_rect_from_bottom_center()
        sprite_width = float(self.rect.width)
        sprite_height = float(self.rect.height)
        half_w = sprite_width / 2.0

        # Visible bounds within the sprite (relative to rect)
        min_y, max_y, min_x, max_x = self._get_sprite_bounds()

        # Compute center/bottom limits so visible area stays inside [0, 128]
        min_center_x = half_w - float(min_x)
        max_center_x = 128.0 - float(max_x) + half_w
        min_bottom = sprite_height - float(min_y)
        max_bottom = 128.0 - float(max_y) + sprite_height

        bounced = False
        if self.bottom_center_x < min_center_x:
            self.bottom_center_x = min_center_x
            self.vx = abs(self.vx)
            bounced = True
        if self.bottom_center_x > max_center_x:
            self.bottom_center_x = max_center_x
            self.vx = -abs(self.vx)
            bounced = True
        if self.bottom_center_y < min_bottom:
            self.bottom_center_y = min_bottom
            self.vy = abs(self.vy)
            bounced = True
        if self.bottom_center_y > max_bottom:
            self.bottom_center_y = max_bottom
            self.vy = -abs(self.vy)
            bounced = True

        # Small random tweak on bounce to avoid loops
        if bounced:
            angle = math.atan2(self.vy, self.vx) + ((random.random() - 0.5) * 0.4)
            self.vx = math.cos(angle)
            self.vy = math.sin(angle)

        self._update_rect_from_bottom_center()
