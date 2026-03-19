"""Draw state implementation."""

import os
import pygame
import random
from states.base_state import BaseState
from state_constants import SETTLE
from dart_colors import get_dart_color


class DrawState(BaseState):
    """Draw state."""

    # Animation constants
    FRAME_DURATION = 0.1  # Seconds per frame
    HIT_MISS_FRAME_COUNT = 4  # Number of frames in hit/miss sprites

    def __init__(self, sound_manager=None):
        """Initialize draw state."""
        super().__init__()
        self.sound_manager = sound_manager
        self.circle_timer = 0.0
        self.winner_determined = False
        self.center_x = 64
        self.center_y = 64
        self.radius = 45
        self.center_change_timer = 0.0
        self.level_initialized = False
        self.current_level = 1
        
        # Secondary display animation state
        self.anim_frame_index = 0
        self.anim_frame_timer = 0.0
        
        # Hit/miss animation state
        self.hit_miss_anims = []  # List of active animations
        self.pending_settle = False  # Waiting for hit animation to finish
        self.pending_state_manager = None  # State manager for delayed transition
        
        # Load assets
        assets_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
        )
        
        # Load target images
        self.target_images = {
            100: pygame.image.load(os.path.join(assets_path, "target_100.png")).convert_alpha(),
            80: pygame.image.load(os.path.join(assets_path, "target_80.png")).convert_alpha(),
            60: pygame.image.load(os.path.join(assets_path, "target_60.png")).convert_alpha(),
            40: pygame.image.load(os.path.join(assets_path, "target_40.png")).convert_alpha(),
        }
        
        # Load countdown_draw animation frames
        self._load_anim_frames(assets_path)
        
        # Load hit/miss sprite frames
        self._load_hit_miss_sprites(assets_path)
        
        # Level to target mapping: Level 1->100, Level 2->80, Level 3->60, Level 4+->40
        self.level_to_target = {
            1: 100,
            2: 80,
            3: 60,
        }
        self.current_target_key = 100

    def _load_anim_frames(self, assets_path):
        """Load animation frames for secondary display."""
        frames_dir = os.path.join(assets_path, "countdown_draw")
        
        self.anim_frames = []
        frame_idx = 0
        while True:
            path = os.path.join(frames_dir, f"countdown_draw_{frame_idx}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                self.anim_frames.append(img)
            except Exception as e:
                print(f"Error loading {path}: {e}")
                break
            frame_idx += 1
        
        print(f"DrawState: Loaded {len(self.anim_frames)} countdown_draw frames")

    def _load_hit_miss_sprites(self, assets_path):
        """Load and split hit/miss sprite sheets into frames."""
        # Load hit sprite sheet
        self.hit_frames = []
        hit_path = os.path.join(assets_path, "hit-4.png")
        if os.path.exists(hit_path):
            try:
                hit_sheet = pygame.image.load(hit_path).convert_alpha()
                frame_width = hit_sheet.get_width() // self.HIT_MISS_FRAME_COUNT
                frame_height = hit_sheet.get_height()
                for i in range(self.HIT_MISS_FRAME_COUNT):
                    frame = pygame.Surface((frame_width, frame_height), pygame.SRCALPHA)
                    frame.blit(hit_sheet, (0, 0), (i * frame_width, 0, frame_width, frame_height))
                    self.hit_frames.append(frame)
                print(f"DrawState: Loaded {len(self.hit_frames)} hit frames ({frame_width}x{frame_height})")
            except Exception as e:
                print(f"Error loading hit sprite: {e}")
        
        # Load miss sprite sheet
        self.miss_frames = []
        miss_path = os.path.join(assets_path, "miss-4.png")
        if os.path.exists(miss_path):
            try:
                miss_sheet = pygame.image.load(miss_path).convert_alpha()
                frame_width = miss_sheet.get_width() // self.HIT_MISS_FRAME_COUNT
                frame_height = miss_sheet.get_height()
                for i in range(self.HIT_MISS_FRAME_COUNT):
                    frame = pygame.Surface((frame_width, frame_height), pygame.SRCALPHA)
                    frame.blit(miss_sheet, (0, 0), (i * frame_width, 0, frame_width, frame_height))
                    self.miss_frames.append(frame)
                print(f"DrawState: Loaded {len(self.miss_frames)} miss frames ({frame_width}x{frame_height})")
            except Exception as e:
                print(f"Error loading miss sprite: {e}")

    def on_enter(self):
        """Reset state when circle appears."""
        self.circle_timer = 0.0
        self.winner_determined = False
        self.center_change_timer = 0.0
        self.level_initialized = False
        self.current_level = 1
        self.current_target_key = 100
        self.data.clear()
        
        # Reset secondary display animation
        self.anim_frame_index = 0
        self.anim_frame_timer = 0.0
        
        # Reset hit/miss animations
        self.hit_miss_anims = []
        self.pending_settle = False
        self.pending_state_manager = None

    def _add_hit_miss_anim(self, x, y, is_hit):
        """Add a new hit or miss animation at the given position."""
        self.hit_miss_anims.append({
            "x": x,
            "y": y,
            "is_hit": is_hit,
            "frame_index": 0,
            "frame_timer": 0.0,
            "finished": False,
        })

    def update(self, button_events, dart_hits=None, active_darts=None, state_manager=None, dt=None):
        """Update draw state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Update secondary display animation (loop continuously)
        if self.anim_frames:
            self.anim_frame_timer += dt
            if self.anim_frame_timer >= self.FRAME_DURATION:
                self.anim_frame_timer -= self.FRAME_DURATION
                self.anim_frame_index = (self.anim_frame_index + 1) % len(self.anim_frames)

        # Update hit/miss animations
        hit_anim_finished = False
        for anim in self.hit_miss_anims:
            if not anim["finished"]:
                anim["frame_timer"] += dt
                if anim["frame_timer"] >= self.FRAME_DURATION:
                    anim["frame_timer"] -= self.FRAME_DURATION
                    if anim["frame_index"] < self.HIT_MISS_FRAME_COUNT - 1:
                        anim["frame_index"] += 1
                    else:
                        anim["finished"] = True
                        if anim["is_hit"]:
                            hit_anim_finished = True

        # Check if we should transition to settle state
        if self.pending_settle and hit_anim_finished:
            if self.pending_state_manager:
                self.pending_state_manager.set_state(SETTLE)
            return

        # If winner already determined, just wait for animation
        if self.winner_determined:
            return

        # Get current level from state_manager
        current_level = 1
        if state_manager:
            current_level = state_manager.get_current_level()

        # Initialize level-specific behavior on first update
        if not self.level_initialized:
            self.current_level = current_level
            
            # Select target image based on level
            # Level 1: target_100, Level 2: target_80, Level 3: target_60, Level 4+: target_40
            self.current_target_key = self.level_to_target.get(current_level, 40)
            
            # Get current target image dimensions for hit detection radius
            current_image = self.target_images[self.current_target_key]
            self.radius = current_image.get_width() // 2
            
            if current_level <= 3:
                # Levels 1-3: Centered position
                self.center_x = 64
                self.center_y = 64
            elif current_level <= 6:
                # Levels 4-6: Randomize center position once at level start
                # Keep center within bounds based on image size
                min_pos = self.radius
                max_pos = 128 - self.radius
                self.center_x = random.randint(min_pos, max_pos)
                self.center_y = random.randint(min_pos, max_pos)
            else:  # Levels 7-9
                # Levels 7-9: Change center every 2 seconds
                # Initialize with random position
                min_pos = self.radius
                max_pos = 128 - self.radius
                self.center_x = random.randint(min_pos, max_pos)
                self.center_y = random.randint(min_pos, max_pos)
            
            self.level_initialized = True

        self.circle_timer += dt

        # Update center position for levels 7-9 every 2 seconds
        if current_level >= 7:
            self.center_change_timer += dt
            if self.center_change_timer >= 2.0:
                min_pos = self.radius
                max_pos = 128 - self.radius
                self.center_x = random.randint(min_pos, max_pos)
                self.center_y = random.randint(min_pos, max_pos)
                self.center_change_timer = 0.0

        # First pass: collect all valid hits (check all darts before determining winner)
        valid_hits = []  # List of (dart_index, x, y, distance_from_center)
        hit_animations = []  # List of (x, y, is_hit) for animations
        
        current_image = self.target_images[self.current_target_key]
        image_rect = current_image.get_rect(center=(self.center_x, self.center_y))
        
        for dart_index, x, y in dart_hits:
            is_hit = False
            distance_from_center = None
            
            # Check if hit is within image bounds
            if image_rect.collidepoint(x, y):
                # Convert to image-local coordinates
                local_x = int(x - image_rect.x)
                local_y = int(y - image_rect.y)
                
                # Check alpha value at hit position (ignore transparent areas)
                try:
                    pixel_alpha = current_image.get_at((local_x, local_y))[3]
                    if pixel_alpha > 0:  # Non-transparent pixel - HIT!
                        is_hit = True
                        # Calculate distance from center for tie-breaking
                        dx = x - self.center_x
                        dy = y - self.center_y
                        distance_from_center = (dx * dx + dy * dy) ** 0.5
                        valid_hits.append((dart_index, x, y, distance_from_center))
                except IndexError:
                    pass  # Hit outside image bounds
            
            # Store animation info for all darts (hits and misses)
            hit_animations.append((x, y, is_hit))
        
        # Determine winner from all valid hits
        if valid_hits and not self.winner_determined:
            # If multiple hits, choose the one closest to center (best shot wins)
            # If tied in distance, choose the first one in the list (earlier dart index)
            winner_hit = min(valid_hits, key=lambda hit: (hit[3], hit[0]))  # Sort by distance, then by dart_index
            winner_dart_index, winner_x, winner_y, _ = winner_hit
            
            color_name, color_rgb = get_dart_color(winner_dart_index)
            self.data = {
                "winner_dart_index": winner_dart_index,
                "winner_color_name": color_name,
                "winner_color_rgb": color_rgb,
                "time_taken": self.circle_timer,
            }
            self.winner_determined = True
            self.pending_settle = True
            self.pending_state_manager = state_manager
            # Play random hit sound
            if self.sound_manager:
                self.sound_manager.play_random_hit()
        
        # Add all hit/miss animations
        for x, y, is_hit in hit_animations:
            self._add_hit_miss_anim(x, y, is_hit)

    def render(self, main_display, secondary_display, get_font):
        """Render draw state."""
        main_display.fill((20, 20, 40))

        # Get current target image and blit centered at target position
        current_image = self.target_images[self.current_target_key]
        image_rect = current_image.get_rect(center=(self.center_x, self.center_y))
        main_display.blit(current_image, image_rect)

        # Render hit/miss animations (only if not finished)
        for anim in self.hit_miss_anims:
            if anim["finished"]:
                continue
            
            if anim["is_hit"] and self.hit_frames:
                frame = self.hit_frames[anim["frame_index"]]
            elif not anim["is_hit"] and self.miss_frames:
                frame = self.miss_frames[anim["frame_index"]]
            else:
                continue
            
            frame_rect = frame.get_rect(center=(anim["x"], anim["y"]))
            main_display.blit(frame, frame_rect)

        # Render looping animation on secondary display
        secondary_display.fill((0, 0, 0))
        if self.anim_frames:
            frame = self.anim_frames[self.anim_frame_index]
            secondary_display.blit(frame, (0, 0))
