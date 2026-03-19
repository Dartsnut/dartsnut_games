"""Register state implementation."""

import pygame
from states.base_state import BaseState
from state_constants import COUNT_DOWN
from dart_colors import get_dart_color


class RegisterState(BaseState):
    """Register state for color selection (2-player mode)."""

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

        # Clear ignored darts list each frame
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

        # Update countdown timers using actual delta time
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
            # Store player colors in state manager
            if state_manager:
                state_manager.set_player_colors(
                    self.data["p1_color"], self.data["p2_color"]
                )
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
        """Render register state with split screen and progress bars."""
        # Clear main display with dark background
        main_display.fill((20, 20, 40))

        # Draw vertical divider line at x=64
        pygame.draw.line(main_display, (100, 100, 100), (64, 0), (64, 128), 1)

        # Render progress bars for countdowns
        # P1 (left side, x 0-63)
        if self.data.get("p1_countdown_timer") is not None:
            countdown_timer = self.data["p1_countdown_timer"]
            countdown_color = self.data.get("p1_countdown_color", (255, 255, 255))
            # Progress bar grows from bottom to top as countdown progresses
            # When timer is 2.0 (just started), bar is 0. When timer is 0.0 (done), bar is full height
            progress = (2.0 - countdown_timer) / 2.0
            bar_height = int(progress * 128)
            if bar_height > 0:
                pygame.draw.rect(
                    main_display, countdown_color, (0, 128 - bar_height, 64, bar_height)
                )

        # P2 (right side, x 64-127)
        if self.data.get("p2_countdown_timer") is not None:
            countdown_timer = self.data["p2_countdown_timer"]
            countdown_color = self.data.get("p2_countdown_color", (255, 255, 255))
            # Progress bar grows from bottom to top as countdown progresses
            progress = (2.0 - countdown_timer) / 2.0
            bar_height = int(progress * 128)
            if bar_height > 0:
                pygame.draw.rect(
                    main_display,
                    countdown_color,
                    (64, 128 - bar_height, 64, bar_height),
                )

        # Render "X" marks for ignored darts
        ignored_darts = self.data.get("ignored_darts", [])
        for x, y, rgb in ignored_darts:
            # Render "x" in the dart's color at the dart's position
            x_font = get_font(12)
            x_text = x_font.render("x", False, rgb)
            x_rect = x_text.get_rect(center=(x, y))
            main_display.blit(x_text, x_rect)

        # Render locked colors
        if self.data.get("p1_color") is not None:
            color = self.data["p1_color"]
            pygame.draw.circle(main_display, color, (32, 64), 20)

        if self.data.get("p2_color") is not None:
            color = self.data["p2_color"]
            pygame.draw.circle(main_display, color, (96, 64), 20)

        # Render "vs" fade-in animation if both colors are locked
        vs_fade_timer = self.data.get("vs_fade_timer")
        if vs_fade_timer is not None:
            alpha = int(vs_fade_timer * 255)
            alpha = max(0, min(255, alpha))  # Clamp to valid range

            vs_font = get_font(20)
            vs_text = vs_font.render("vs", False, (255, 255, 255))
            vs_text.set_alpha(alpha)
            vs_rect = vs_text.get_rect(center=(64, 64))
            main_display.blit(vs_text, vs_rect)

        # Render instructions
        font = get_font(6)
        if self.data.get("p1_color") is None:
            p1_text = font.render("p1", False, (200, 200, 200))
            main_display.blit(p1_text, (10, 10))
        if self.data.get("p2_color") is None:
            p2_text = font.render("p2", False, (200, 200, 200))
            main_display.blit(p2_text, (100, 10))
