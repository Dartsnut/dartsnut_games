#!/usr/bin/env python3
"""
Debug Character Animation Viewer

This script displays all character animations as they appear in the game.
Shows all 12 character variants (0-11) with their Death, Hurt, and Idle animations.
"""

import os
import sys
import pygame
from typing import List, Tuple

# Add current directory to path for imports
sys.path.append(".")

from settings import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    SPRITE_TILE,
    ASSETS_DIR,
    BAD_GUY_VARIANTS,
)

# Initialize Pygame
pygame.init()


class CharacterDebugViewer:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH * 4, SCREEN_HEIGHT * 3))
        pygame.display.set_caption("Character Animation Debug Viewer")
        self.clock = pygame.time.Clock()
        self.running = True

        # Load all character animations
        self.characters = self._load_all_characters()

        # Animation state
        self.animation_timer = 0
        self.animation_speed = 6  # frames per animation frame (same as game)
        self.current_frame = 0

        # Display state
        self.current_character = 0
        self.current_animation = 0  # 0: Idle, 1: Hurt, 2: Death
        self.animation_names = ["Idle", "Hurt", "Death"]

        # Hit box testing
        self.show_hit_zones = False

        # Grid layout for displaying multiple characters
        self.grid_cols = 4
        self.grid_rows = 3
        self.cell_width = SCREEN_WIDTH
        self.cell_height = SCREEN_HEIGHT

        # Font for UI
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 16)

    def _load_all_characters(self) -> List[dict]:
        """Load all character animations from Game Art folder."""
        characters = []

        for char_id in range(BAD_GUY_VARIANTS):
            char_data = {
                "id": char_id,
                "idle_frames": [],
                "hurt_frames": [],
                "death_frames": [],
                "name": f"Character {char_id}",
            }

            # Load Idle animation
            idle_path = os.path.join(ASSETS_DIR, str(char_id), "Idle.png")
            if os.path.exists(idle_path):
                idle_sheet = pygame.image.load(idle_path).convert_alpha()
                char_data["idle_frames"] = self._slice_sheet(idle_sheet)

            # Load Hurt animation
            hurt_path = os.path.join(ASSETS_DIR, str(char_id), "Hurt.png")
            if os.path.exists(hurt_path):
                hurt_sheet = pygame.image.load(hurt_path).convert_alpha()
                char_data["hurt_frames"] = self._slice_sheet(hurt_sheet)

            # Load Death animation
            death_path = os.path.join(ASSETS_DIR, str(char_id), "Death.png")
            if os.path.exists(death_path):
                death_sheet = pygame.image.load(death_path).convert_alpha()
                char_data["death_frames"] = self._slice_sheet(death_sheet)

            characters.append(char_data)
            print(
                f"Loaded character {char_id}: {len(char_data['idle_frames'])} idle, "
                f"{len(char_data['hurt_frames'])} hurt, {len(char_data['death_frames'])} death frames"
            )

        return characters

    def _slice_sheet(self, sheet: pygame.Surface) -> List[pygame.Surface]:
        """Slice a sprite sheet into individual frames."""
        frames = []
        width, height = sheet.get_size()
        frame_count = width // SPRITE_TILE

        for i in range(frame_count):
            frame = sheet.subsurface(
                pygame.Rect(i * SPRITE_TILE, 0, SPRITE_TILE, SPRITE_TILE)
            ).convert_alpha()
            frames.append(frame)

        return frames

    def _get_current_frames(self) -> List[pygame.Surface]:
        """Get the current animation frames for the selected character and animation."""
        char = self.characters[self.current_character]

        if self.current_animation == 0:  # Idle
            return char["idle_frames"]
        elif self.current_animation == 1:  # Hurt
            return char["hurt_frames"]
        else:  # Death
            return char["death_frames"]

    def _handle_input(self):
        """Handle keyboard input for navigation."""
        # Initialize key states if they don't exist
        if not hasattr(self, "_key_states"):
            self._key_states = {
                "left": False,
                "right": False,
                "up": False,
                "down": False,
                "space": False,
            }

        keys = pygame.key.get_pressed()

        # Character selection (0-11) - LEFT/RIGHT or A/D
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and not self._key_states["left"]:
            self.current_character = (self.current_character - 1) % len(self.characters)
            self.current_frame = 0  # Reset animation frame
            print(f"Selected character {self.current_character}")
        self._key_states["left"] = keys[pygame.K_LEFT] or keys[pygame.K_a]

        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and not self._key_states["right"]:
            self.current_character = (self.current_character + 1) % len(self.characters)
            self.current_frame = 0  # Reset animation frame
            print(f"Selected character {self.current_character}")
        self._key_states["right"] = keys[pygame.K_RIGHT] or keys[pygame.K_d]

        # Animation selection (0: Idle, 1: Hurt, 2: Death) - UP/DOWN or W/S
        if (keys[pygame.K_UP] or keys[pygame.K_w]) and not self._key_states["up"]:
            self.current_animation = (self.current_animation - 1) % 3
            self.current_frame = 0  # Reset animation frame
            print(f"Selected animation: {self.animation_names[self.current_animation]}")
        self._key_states["up"] = keys[pygame.K_UP] or keys[pygame.K_w]

        if (keys[pygame.K_DOWN] or keys[pygame.K_s]) and not self._key_states["down"]:
            self.current_animation = (self.current_animation + 1) % 3
            self.current_frame = 0  # Reset animation frame
            print(f"Selected animation: {self.animation_names[self.current_animation]}")
        self._key_states["down"] = keys[pygame.K_DOWN] or keys[pygame.K_s]

        # Toggle animation pause - SPACE
        if keys[pygame.K_SPACE] and not self._key_states["space"]:
            self.animation_paused = not getattr(self, "animation_paused", False)
            print(f"Animation {'paused' if self.animation_paused else 'resumed'}")
        self._key_states["space"] = keys[pygame.K_SPACE]

        # Toggle hit zones - H key
        if keys[pygame.K_h] and not getattr(self, "_h_pressed", False):
            self.show_hit_zones = not self.show_hit_zones
            print(f"Hit zones {'enabled' if self.show_hit_zones else 'disabled'}")
            self._h_pressed = True
        elif not keys[pygame.K_h]:
            self._h_pressed = False

    def _handle_mouse_click(self, event):
        """Handle mouse click events for hit box testing."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left mouse button
                mouse_x, mouse_y = event.pos
                print(f"Mouse click at ({mouse_x}, {mouse_y})")

                # Check if click is within the detailed view area
                detail_x = SCREEN_WIDTH * 3 + 16
                detail_y = 16
                detail_size = 96

                if (
                    detail_x <= mouse_x <= detail_x + detail_size
                    and detail_y <= mouse_y <= detail_y + detail_size
                ):
                    # Click is on the detailed character view - trigger death animation
                    print(
                        f"Triggering death animation for character {self.current_character}"
                    )
                    self.current_animation = 2  # Switch to death animation
                    self.current_frame = 0  # Reset to first frame
                    return True

                # Check if click is within any character in the grid
                for i, char in enumerate(self.characters):
                    row = i // self.grid_cols
                    col = i % self.grid_cols

                    x = col * self.cell_width
                    y = row * self.cell_height

                    if (
                        x <= mouse_x <= x + self.cell_width
                        and y <= mouse_y <= y + self.cell_height
                    ):
                        # Click is on character in grid - switch to that character and trigger death
                        print(
                            f"Clicked on character {i}, switching and triggering death animation"
                        )
                        self.current_character = i
                        self.current_animation = 2  # Death animation
                        self.current_frame = 0
                        return True

                print("Click not on any character")
        return False

    def _draw_hit_zones(self, surface, x, y, frame):
        """Draw hit zones for the current frame."""
        if not self.show_hit_zones or not frame:
            return

        # Get sprite bounds (non-transparent pixels)
        sprite_width = frame.get_width()
        sprite_height = frame.get_height()

        min_x = sprite_width
        max_x = 0
        min_y = sprite_height
        max_y = 0

        # Find bounding box of non-transparent pixels
        for py in range(sprite_height):
            for px in range(sprite_width):
                pixel = frame.get_at((px, py))
                if pixel.a > 0:  # Non-transparent pixel
                    min_x = min(min_x, px)
                    max_x = max(max_x, px)
                    min_y = min(min_y, py)
                    max_y = max(max_y, py)

        if min_x >= max_x or min_y >= max_y:
            return  # No visible pixels

        # Calculate hit zones based on game logic
        visible_height = max_y - min_y
        visible_width = max_x - min_x

        # Head zone: top 20% of visible sprite
        head_height = int(visible_height * 0.2)
        head_rect = pygame.Rect(x + min_x, y + min_y, visible_width, head_height)
        pygame.draw.rect(surface, (255, 0, 0), head_rect, 2)  # Red for head

        # Body zone: rectangle below head, height 50% of visible sprite, width 50% of visible sprite, centered
        body_height = int(visible_height * 0.5)
        body_width = int(visible_width * 0.5)
        body_start_y = y + min_y + head_height
        body_start_x = x + min_x + (visible_width - body_width) // 2
        body_rect = pygame.Rect(body_start_x, body_start_y, body_width, body_height)
        pygame.draw.rect(surface, (0, 255, 0), body_rect, 2)  # Green for body

        # Limbs zone: everything else
        visible_rect = pygame.Rect(x + min_x, y + min_y, visible_width, visible_height)
        pygame.draw.rect(
            surface, (0, 0, 255), visible_rect, 2
        )  # Blue outline for limbs

    def _update_animation(self):
        """Update animation frame."""
        if getattr(self, "animation_paused", False):
            return

        self.animation_timer += 1
        if self.animation_timer >= self.animation_speed:
            self.animation_timer = 0
            frames = self._get_current_frames()
            if frames:
                self.current_frame = (self.current_frame + 1) % len(frames)

    def _draw_character_grid(self):
        """Draw all characters in a grid layout."""
        for i, char in enumerate(self.characters):
            row = i // self.grid_cols
            col = i % self.grid_cols

            x = col * self.cell_width
            y = row * self.cell_height

            # Draw background
            bg_color = (40, 40, 40) if i != self.current_character else (60, 60, 60)
            pygame.draw.rect(
                self.screen, bg_color, (x, y, self.cell_width, self.cell_height)
            )
            pygame.draw.rect(
                self.screen,
                (100, 100, 100),
                (x, y, self.cell_width, self.cell_height),
                2,
            )

            # Draw character frames (show all animations)
            frame_size = 32
            start_x = x + 10
            start_y = y + 10

            # Idle frames
            if char["idle_frames"]:
                for j, frame in enumerate(
                    char["idle_frames"][:3]
                ):  # Show first 3 frames
                    scaled_frame = pygame.transform.scale(
                        frame, (frame_size, frame_size)
                    )
                    self.screen.blit(
                        scaled_frame, (start_x + j * (frame_size + 5), start_y)
                    )

            # Hurt frames
            if char["hurt_frames"]:
                for j, frame in enumerate(
                    char["hurt_frames"][:3]
                ):  # Show first 3 frames
                    scaled_frame = pygame.transform.scale(
                        frame, (frame_size, frame_size)
                    )
                    self.screen.blit(
                        scaled_frame,
                        (start_x + j * (frame_size + 5), start_y + frame_size + 5),
                    )

            # Death frames
            if char["death_frames"]:
                for j, frame in enumerate(
                    char["death_frames"][:3]
                ):  # Show first 3 frames
                    scaled_frame = pygame.transform.scale(
                        frame, (frame_size, frame_size)
                    )
                    self.screen.blit(
                        scaled_frame,
                        (
                            start_x + j * (frame_size + 5),
                            start_y + (frame_size + 5) * 2,
                        ),
                    )

            # Character label
            label = self.font.render(f"Char {i}", True, (255, 255, 255))
            self.screen.blit(label, (x + 5, y + 5))

    def _draw_detailed_view(self):
        """Draw detailed view of current character."""
        # Draw large version of current character
        frames = self._get_current_frames()
        if frames:
            current_frame = frames[self.current_frame]
            # Scale up for detailed view
            large_frame = pygame.transform.scale(current_frame, (96, 96))

            # Position in center of a dedicated area
            detail_x = SCREEN_WIDTH * 3 + 16
            detail_y = 16
            self.screen.blit(large_frame, (detail_x, detail_y))

            # Draw hit zones if enabled
            self._draw_hit_zones(self.screen, detail_x, detail_y, current_frame)

            # Draw frame info
            info_y = detail_y + 100
            frame_text = self.small_font.render(
                f"Frame: {self.current_frame + 1}/{len(frames)}", True, (255, 255, 255)
            )
            self.screen.blit(frame_text, (detail_x, info_y))

            anim_text = self.small_font.render(
                f"Animation: {self.animation_names[self.current_animation]}",
                True,
                (255, 255, 255),
            )
            self.screen.blit(anim_text, (detail_x, info_y + 20))

            char_text = self.small_font.render(
                f"Character: {self.current_character}", True, (255, 255, 255)
            )
            self.screen.blit(char_text, (detail_x, info_y + 40))

    def _draw_controls(self):
        """Draw control instructions."""
        controls = [
            "CONTROLS:",
            "← → or A/D : Select Character",
            "↑ ↓ or W/S : Select Animation",
            "SPACE : Pause/Resume",
            "H : Toggle Hit Zones",
            "MOUSE CLICK : Trigger Death",
            "ESC : Exit",
        ]

        y = SCREEN_HEIGHT * 2 + 20
        for i, control in enumerate(controls):
            color = (255, 255, 0) if i == 0 else (200, 200, 200)
            text = self.small_font.render(control, True, color)
            self.screen.blit(text, (10, y + i * 20))

        # Draw current status
        status_y = y + len(controls) * 20 + 10
        status_text = f"Current: Char {self.current_character}, {self.animation_names[self.current_animation]}"
        if getattr(self, "animation_paused", False):
            status_text += " (PAUSED)"
        status_surface = self.small_font.render(status_text, True, (255, 255, 255))
        self.screen.blit(status_surface, (10, status_y))

    def run(self):
        """Main game loop."""
        print("Character Debug Viewer Started")
        print("Controls:")
        print("  ← → or A/D : Select Character")
        print("  ↑ ↓ or W/S : Select Animation")
        print("  SPACE : Pause/Resume Animation")
        print("  H : Toggle Hit Zones")
        print("  MOUSE CLICK : Trigger Death Animation")
        print("  ESC : Exit")

        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self._handle_mouse_click(event)

            self._handle_input()
            self._update_animation()

            # Clear screen
            self.screen.fill((20, 20, 20))

            # Draw character grid
            self._draw_character_grid()

            # Draw detailed view
            self._draw_detailed_view()

            # Draw controls
            self._draw_controls()

            # Update display
            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()
        print("Character Debug Viewer Closed")


if __name__ == "__main__":
    try:
        viewer = CharacterDebugViewer()
        viewer.run()
    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()
        pygame.quit()
