"""Register state implementation."""

import os
import pygame
from states.base_state import BaseState
from state_constants import COUNT_DOWN
from dart_colors import get_dart_color


class RegisterState(BaseState):
    """Register state for color selection."""

    # Animation constants
    BG_FRAME_DURATION = 0.25  # Seconds per background frame
    GUN_FRAME_DURATION = 0.05  # Seconds per gun frame (~20 FPS)
    GUN_Y_POSITION = 47  # Y position for gun GIFs
    GUN_MAX_FRAME = 41  # Only play frames 0-41

    def __init__(self, engine=None, sound_manager=None):
        """Initialize register state."""
        super().__init__()
        self.sound_manager = sound_manager
        self.data["p1_color"] = None
        self.data["p2_color"] = None
        self.data["p1_countdown_timer"] = None
        self.data["p2_countdown_timer"] = None
        self.data["p1_countdown_color"] = None
        self.data["p2_countdown_color"] = None
        self.data["vs_fade_timer"] = None
        self.data["ignored_darts"] = []  # List of (x, y, rgb) for ignored darts

        # Animation state
        self.bg_frame_timer = 0.0
        self.bg_frame_index = 0
        self.p1_gun_frame_timer = 0.0
        self.p1_gun_frame_index = 0
        self.p2_gun_frame_timer = 0.0
        self.p2_gun_frame_index = 0

        # Load assets
        self._load_assets()

    def _load_assets(self):
        """Load all assets for the register state."""
        assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
        )
        gun_frames_dir = os.path.join(assets_dir, "gun_frames")

        # Load background frames
        self.bg_frames = []
        for i in [1, 2]:
            path = os.path.join(assets_dir, f"checkin_{i}.png")
            if os.path.exists(path):
                try:
                    img = pygame.image.load(path).convert_alpha()
                    self.bg_frames.append(img)
                    print(f"Loaded background frame: {path}")
                except Exception as e:
                    print(f"Error loading {path}: {e}")
            else:
                print(f"Background frame not found: {path}")

        # Load left gun frames from gun_frames subfolder
        self.gun_left_frames = []
        frame_idx = 0
        while True:
            path = os.path.join(gun_frames_dir, f"checkin_gun_left_{frame_idx}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                self.gun_left_frames.append(img)
            except Exception as e:
                print(f"Error loading {path}: {e}")
                break
            frame_idx += 1

        # Load right gun frames from gun_frames subfolder
        self.gun_right_frames = []
        frame_idx = 0
        while True:
            path = os.path.join(gun_frames_dir, f"checkin_gun_right_{frame_idx}.png")
            if not os.path.exists(path):
                break
            try:
                img = pygame.image.load(path).convert_alpha()
                self.gun_right_frames.append(img)
            except Exception as e:
                print(f"Error loading {path}: {e}")
                break
            frame_idx += 1

        print(f"Assets dir: {assets_dir}")
        print(f"Loaded {len(self.bg_frames)} background frames")
        print(f"Loaded {len(self.gun_left_frames)} left gun frames")
        print(f"Loaded {len(self.gun_right_frames)} right gun frames")

    def on_enter(self):
        """Initialize register state when entering."""
        self.data["p1_color"] = None
        self.data["p2_color"] = None
        self.data["p1_countdown_timer"] = None
        self.data["p2_countdown_timer"] = None
        self.data["p1_countdown_color"] = None
        self.data["p2_countdown_color"] = None
        self.data["vs_fade_timer"] = None
        self.data["ignored_darts"] = []

        # Reset animation state
        self.bg_frame_timer = 0.0
        self.bg_frame_index = 0
        self.p1_gun_frame_timer = 0.0
        self.p1_gun_frame_index = 0
        self.p2_gun_frame_timer = 0.0
        self.p2_gun_frame_index = 0

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update register state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0  # Default to 60 FPS if dt not provided

        # Update background animation timer
        self.bg_frame_timer += dt
        if self.bg_frame_timer >= self.BG_FRAME_DURATION:
            self.bg_frame_timer -= self.BG_FRAME_DURATION
            if self.bg_frames:
                self.bg_frame_index = (self.bg_frame_index + 1) % len(self.bg_frames)
                print(f"BG frame: {self.bg_frame_index}")

        # Update gun animation timers (only play frames 0 to GUN_MAX_FRAME)
        if self.data.get("p1_countdown_timer") is not None:
            self.p1_gun_frame_timer += dt
            if self.p1_gun_frame_timer >= self.GUN_FRAME_DURATION:
                self.p1_gun_frame_timer = 0.0
                if self.gun_left_frames:
                    self.p1_gun_frame_index = (self.p1_gun_frame_index + 1) % (
                        self.GUN_MAX_FRAME + 1
                    )
        else:
            # Reset gun animation when countdown stops
            self.p1_gun_frame_timer = 0.0
            self.p1_gun_frame_index = 0

        if self.data.get("p2_countdown_timer") is not None:
            self.p2_gun_frame_timer += dt
            if self.p2_gun_frame_timer >= self.GUN_FRAME_DURATION:
                self.p2_gun_frame_timer = 0.0
                if self.gun_right_frames:
                    self.p2_gun_frame_index = (self.p2_gun_frame_index + 1) % (
                        self.GUN_MAX_FRAME + 1
                    )
        else:
            # Reset gun animation when countdown stops
            self.p2_gun_frame_timer = 0.0
            self.p2_gun_frame_index = 0

        # Clear ignored darts list each frame (will rebuild based on current active darts)
        self.data["ignored_darts"] = []

        # Determine currently active colors on each side
        p1_active_color = None
        p2_active_color = None

        if self.data["p1_color"] is not None:
            p1_active_color = self.data["p1_color"]
        elif self.data["p1_countdown_color"] is not None:
            p1_active_color = self.data["p1_countdown_color"]

        if self.data["p2_color"] is not None:
            p2_active_color = self.data["p2_color"]
        elif self.data["p2_countdown_color"] is not None:
            p2_active_color = self.data["p2_countdown_color"]

        # Check for active darts on each side
        p1_active_dart = None
        p2_active_dart = None

        for dart_index, x, y in active_darts:
            color_name, rgb = get_dart_color(dart_index)

            if x < 64:  # Left side - P1
                if p1_active_dart is None:
                    # Check if this color is active on the opposite side (P2)
                    if p2_active_color == rgb:
                        # Same color active on opposite side, ignore and mark for X display
                        self.data["ignored_darts"].append((x, y, rgb))
                    else:
                        p1_active_dart = (dart_index, x, y)
            else:  # Right side - P2
                if p2_active_dart is None:
                    # Check if this color is active on the opposite side (P1)
                    if p1_active_color == rgb:
                        # Same color active on opposite side, ignore and mark for X display
                        self.data["ignored_darts"].append((x, y, rgb))
                    else:
                        p2_active_dart = (dart_index, x, y)

        # Handle P1 (left side)
        if p1_active_dart is not None:
            # Dart exists on left side
            dart_index, x, y = p1_active_dart
            color_name, rgb = get_dart_color(dart_index)
            print(
                f"P1 dart detected: idx={dart_index}, x={x}, y={y}, color={color_name}"
            )

            # Ignore same color dart (if color is already locked or counting down with same color)
            if self.data["p1_color"] == rgb:
                # Same color already locked, ignore
                pass
            elif (
                self.data["p1_countdown_color"] == rgb
                and self.data["p1_countdown_timer"] is not None
            ):
                # Same color already counting down, ignore
                pass
            elif (
                self.data["p1_color"] is None
                and self.data["p1_countdown_timer"] is None
            ):
                # Start countdown for P1
                self.data["p1_countdown_timer"] = 2.0
                self.data["p1_countdown_color"] = rgb
                print(f"P1 countdown started: {rgb}")
                # Play checkin sound
                if self.sound_manager:
                    self.sound_manager.play_sfx("checkin")
        else:
            # No dart on left side - cancel countdown if active
            if self.data["p1_countdown_timer"] is not None:
                self.data["p1_countdown_timer"] = None
                self.data["p1_countdown_color"] = None

        # Handle P2 (right side)
        if p2_active_dart is not None:
            # Dart exists on right side
            dart_index, x, y = p2_active_dart
            color_name, rgb = get_dart_color(dart_index)

            # Ignore same color dart (if color is already locked or counting down with same color)
            if self.data["p2_color"] == rgb:
                # Same color already locked, ignore
                pass
            elif (
                self.data["p2_countdown_color"] == rgb
                and self.data["p2_countdown_timer"] is not None
            ):
                # Same color already counting down, ignore
                pass
            elif (
                self.data["p2_color"] is None
                and self.data["p2_countdown_timer"] is None
            ):
                # Start countdown for P2
                self.data["p2_countdown_timer"] = 2.0
                self.data["p2_countdown_color"] = rgb
                # Play checkin sound
                if self.sound_manager:
                    self.sound_manager.play_sfx("checkin")
        else:
            # No dart on right side - cancel countdown if active
            if self.data["p2_countdown_timer"] is not None:
                self.data["p2_countdown_timer"] = None
                self.data["p2_countdown_color"] = None

        # Update countdown timers using actual delta time for smooth progress
        if self.data["p1_countdown_timer"] is not None:
            self.data["p1_countdown_timer"] -= dt
            if self.data["p1_countdown_timer"] <= 0:
                # Lock P1 color
                self.data["p1_color"] = self.data["p1_countdown_color"]
                self.data["p1_countdown_timer"] = None
                self.data["p1_countdown_color"] = None

        if self.data["p2_countdown_timer"] is not None:
            self.data["p2_countdown_timer"] -= dt
            if self.data["p2_countdown_timer"] <= 0:
                # Lock P2 color
                self.data["p2_color"] = self.data["p2_countdown_color"]
                self.data["p2_countdown_timer"] = None
                self.data["p2_countdown_color"] = None

        # Check if both colors are locked
        if (
            self.data["p1_color"] is not None
            and self.data["p2_color"] is not None
            and self.data["vs_fade_timer"] is None
        ):
            # Start "vs" fade-in animation
            self.data["vs_fade_timer"] = 0.0

        # Update "vs" fade-in animation
        if self.data["vs_fade_timer"] is not None:
            self.data["vs_fade_timer"] += dt
            if self.data["vs_fade_timer"] >= 1.0:
                # Animation complete, transition to count_down state
                if state_manager:
                    state_manager.set_state(COUNT_DOWN)

    def render(self, main_display, secondary_display, get_font):
        """Render register state with background animation and gun GIFs."""
        # Fill with black first (background has transparency)
        main_display.fill((0, 0, 0))

        # 1. Render background animation (checkin_1/2.png loop)
        if self.bg_frames:
            bg_frame = self.bg_frames[self.bg_frame_index]
            main_display.blit(bg_frame, (0, 0))

        # 2. Render gun GIFs when countdown is active or registration complete
        # Left gun at x=32 (centered on left half)
        if self.gun_left_frames:
            if self.data.get("p1_countdown_timer") is not None:
                # During countdown: show animated frame
                gun_frame = self.gun_left_frames[self.p1_gun_frame_index]
                gun_rect = gun_frame.get_rect(center=(32, self.GUN_Y_POSITION))
                main_display.blit(gun_frame, gun_rect)
            elif self.data.get("p1_color") is not None:
                # Registration complete: show frame 41
                gun_frame = self.gun_left_frames[self.GUN_MAX_FRAME]
                gun_rect = gun_frame.get_rect(center=(32, self.GUN_Y_POSITION))
                main_display.blit(gun_frame, gun_rect)

        # Right gun at x=96 (centered on right half)
        if self.gun_right_frames:
            if self.data.get("p2_countdown_timer") is not None:
                # During countdown: show animated frame
                gun_frame = self.gun_right_frames[self.p2_gun_frame_index]
                gun_rect = gun_frame.get_rect(center=(96, self.GUN_Y_POSITION))
                main_display.blit(gun_frame, gun_rect)
            elif self.data.get("p2_color") is not None:
                # Registration complete: show frame 41
                gun_frame = self.gun_right_frames[self.GUN_MAX_FRAME]
                gun_rect = gun_frame.get_rect(center=(96, self.GUN_Y_POSITION))
                main_display.blit(gun_frame, gun_rect)

        # 3. Draw vertical divider line at x=64
        pygame.draw.line(main_display, (100, 100, 100), (64, 0), (64, 128), 1)

        # 4. Render "X" marks for ignored darts
        ignored_darts = self.data.get("ignored_darts", [])
        for x, y, rgb in ignored_darts:
            # Render "x" in the dart's color at the dart's position
            x_font = get_font(12)
            x_text = x_font.render("x", True, rgb)
            x_rect = x_text.get_rect(center=(x, y))
            main_display.blit(x_text, x_rect)

        # 5. Render "vs" fade-in animation if both colors are locked
        vs_fade_timer = self.data.get("vs_fade_timer")
        if vs_fade_timer is not None:
            alpha = int(vs_fade_timer * 255)
            alpha = max(0, min(255, alpha))  # Clamp to valid range

            vs_font = get_font(20)
            vs_text = vs_font.render("vs", True, (255, 255, 255))
            vs_text.set_alpha(alpha)
            vs_rect = vs_text.get_rect(center=(64, 64))
            main_display.blit(vs_text, vs_rect)
