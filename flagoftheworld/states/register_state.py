"""Register state implementation."""

import os
import pygame
from states.base_state import BaseState
from state_constants import COUNT_DOWN
from dart_colors import get_dart_color
from sprite_animation import SpriteManager


class RegisterState(BaseState):
    """Register state for color selection (multi-player mode)."""

    def __init__(self, engine=None, sound_manager=None):
        """Initialize register state."""
        super().__init__()
        self.sound_manager = sound_manager
        self.data["p1_color"] = None
        self.data["p2_color"] = None
        self.data["p3_color"] = None
        self.data["p4_color"] = None
        self.data["p1_countdown_timer"] = None
        self.data["p2_countdown_timer"] = None
        self.data["p3_countdown_timer"] = None
        self.data["p4_countdown_timer"] = None
        self.data["p1_countdown_color"] = None
        self.data["p2_countdown_color"] = None
        self.data["p3_countdown_color"] = None
        self.data["p4_countdown_color"] = None
        self.data["vs_fade_timer"] = None
        self.data["ignored_darts"] = []  # List of (x, y, rgb) for ignored darts
        # Initialize sprite manager for dart animations
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.sprite_manager = SpriteManager(base_dir)
        # Track active dart animations: dart_index -> DartHitAnimation
        self.dart_animations = {}

    def on_enter(self):
        """Initialize register state when entering."""
        self.data["p1_color"] = None
        self.data["p2_color"] = None
        self.data["p3_color"] = None
        self.data["p4_color"] = None
        self.data["p1_countdown_timer"] = None
        self.data["p2_countdown_timer"] = None
        self.data["p3_countdown_timer"] = None
        self.data["p4_countdown_timer"] = None
        self.data["p1_countdown_color"] = None
        self.data["p2_countdown_color"] = None
        self.data["p3_countdown_color"] = None
        self.data["p4_countdown_color"] = None
        self.data["vs_fade_timer"] = None
        self.data["ignored_darts"] = []
        # Clear dart animations when entering state
        self.dart_animations.clear()

    def _get_player_for_position(self, x, y, game_mode):
        """Determine which player area a position belongs to based on game mode.
        
        Uses vertical splits for all modes.
        
        Args:
            x: X coordinate
            y: Y coordinate
            game_mode: Game mode string
            
        Returns:
            str: Player identifier ("p1", "p2", "p3", "p4") or None
        """
        if game_mode == "two_player":
            # Left/right split
            if x < 64:
                return "p1"
            else:
                return "p2"
        elif game_mode == "three_player":
            # Three vertical zones
            if x < 43:  # Left third
                return "p1"
            elif x < 86:  # Middle third
                return "p2"
            else:  # Right third
                return "p3"
        elif game_mode == "four_player":
            # Four vertical zones
            if x < 32:  # Left quarter
                return "p1"
            elif x < 64:  # Second quarter
                return "p2"
            elif x < 96:  # Third quarter
                return "p3"
            else:  # Right quarter
                return "p4"
        return None

    def _get_active_colors(self):
        """Get currently active colors for all players.
        
        Returns:
            dict: Mapping of player to active color (RGB tuple or None)
        """
        active = {}
        for player in ["p1", "p2", "p3", "p4"]:
            color_key = f"{player}_color"
            countdown_color_key = f"{player}_countdown_color"
            if self.data.get(color_key) is not None:
                active[player] = self.data[color_key]
            elif self.data.get(countdown_color_key) is not None:
                active[player] = self.data[countdown_color_key]
            else:
                active[player] = None
        return active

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

        # Get game mode
        game_mode = "two_player"
        if state_manager:
            game_mode = state_manager.get_settings().get_game_mode()
        self.data["game_mode"] = game_mode  # Store for render

        # Clear ignored darts list each frame
        self.data["ignored_darts"] = []

        # Get active colors for all players
        active_colors = self._get_active_colors()

        # Determine which players are needed for this game mode
        required_players = []
        if game_mode == "two_player":
            required_players = ["p1", "p2"]
        elif game_mode == "three_player":
            required_players = ["p1", "p2", "p3"]
        elif game_mode == "four_player":
            required_players = ["p1", "p2", "p3", "p4"]

        # Track active darts per player
        player_active_darts = {p: None for p in required_players}

        # Assign darts to players based on position
        for dart_index, x, y in active_darts:
            color_name, rgb = get_dart_color(dart_index)
            player = self._get_player_for_position(x, y, game_mode)
            
            if player and player in required_players:
                if player_active_darts[player] is None:
                    # Check if this color is already active for another player
                    color_taken = False
                    for other_player, other_color in active_colors.items():
                        if other_player != player and other_color == rgb:
                            color_taken = True
                            break
                    
                    if color_taken:
                        # Same color active for another player, ignore and mark for X display
                        self.data["ignored_darts"].append((x, y, rgb))
                    else:
                        player_active_darts[player] = (dart_index, x, y)

        # Handle each player's dart
        for player in required_players:
            active_dart = player_active_darts[player]
            color_key = f"{player}_color"
            countdown_timer_key = f"{player}_countdown_timer"
            countdown_color_key = f"{player}_countdown_color"
            
            if active_dart is not None:
                # Dart exists for this player
                dart_index, x, y = active_dart
                color_name, rgb = get_dart_color(dart_index)
                
                # Ignore same color dart (if color is already locked or counting down)
                if self.data[color_key] == rgb:
                    # Same color already locked, ignore
                    pass
                elif (
                    self.data.get(countdown_color_key) == rgb
                    and self.data.get(countdown_timer_key) is not None
                ):
                    # Same color already counting down, ignore
                    pass
                elif (
                    self.data[color_key] is None
                    and self.data.get(countdown_timer_key) is None
                ):
                    # Start countdown for this player
                    self.data[countdown_timer_key] = 2.0
                    self.data[countdown_color_key] = rgb
                    # Play checkin sound
                    if self.sound_manager:
                        self.sound_manager.play_sfx("checkin")
            else:
                # No dart for this player - cancel countdown if active
                if self.data.get(countdown_timer_key) is not None:
                    self.data[countdown_timer_key] = None
                    self.data[countdown_color_key] = None

        # Update countdown timers for all players
        for player in required_players:
            countdown_timer_key = f"{player}_countdown_timer"
            countdown_color_key = f"{player}_countdown_color"
            color_key = f"{player}_color"
            
            if self.data.get(countdown_timer_key) is not None:
                self.data[countdown_timer_key] -= dt
                if self.data[countdown_timer_key] <= 0:
                    # Lock player color
                    self.data[color_key] = self.data[countdown_color_key]
                    self.data[countdown_timer_key] = None
                    self.data[countdown_color_key] = None

        # Check if all required players have locked colors
        all_locked = all(self.data.get(f"{p}_color") is not None for p in required_players)
        
        if all_locked and self.data["vs_fade_timer"] is None:
            # Store player colors in state manager
            if state_manager:
                p1_color = self.data["p1_color"]
                p2_color = self.data["p2_color"]
                p3_color = self.data.get("p3_color")
                p4_color = self.data.get("p4_color")
                state_manager.set_player_colors(p1_color, p2_color, p3_color, p4_color)
            # Start "vs" fade-in animation
            self.data["vs_fade_timer"] = 0.0

        # Update "vs" fade-in animation
        if self.data["vs_fade_timer"] is not None:
            self.data["vs_fade_timer"] += dt
            if self.data["vs_fade_timer"] >= 1.0:
                # Animation complete, transition to count_down state
                if state_manager:
                    state_manager.set_state(COUNT_DOWN)

        # Update active dart animations
        # Track which dart indices are currently active (excluding ignored darts)
        active_dart_indices = set()
        ignored_positions = {(x, y) for x, y, _ in self.data["ignored_darts"]}
        
        for dart_index, x, y in active_darts:
            # Skip ignored darts
            if (x, y) in ignored_positions:
                continue
                
            active_dart_indices.add(dart_index)
            color_name, _ = get_dart_color(dart_index)
            
            # Create or update animation for this dart
            if dart_index not in self.dart_animations:
                # Create new animation
                animation = self.sprite_manager.create_animation(x, y, color_name)
                if animation:
                    self.dart_animations[dart_index] = animation
            else:
                # Update existing animation position and frame
                animation = self.dart_animations[dart_index]
                animation.set_position(x, y)
                animation.update(dt)
        
        # Remove animations for darts that are no longer active
        inactive_indices = set(self.dart_animations.keys()) - active_dart_indices
        for dart_index in inactive_indices:
            del self.dart_animations[dart_index]
        
        # Update animations for active darts
        for dart_index in active_dart_indices:
            if dart_index in self.dart_animations:
                self.dart_animations[dart_index].update(dt)

    def render(self, main_display, secondary_display, get_font):
        """Render register state with split screen and progress bars."""
        # Clear main display with dark background
        main_display.fill((20, 20, 40))

        # Get game mode from data (set during update)
        game_mode = self.data.get("game_mode", "two_player")

        # Draw dividers based on game mode (vertical splits)
        if game_mode == "two_player":
            # Draw vertical divider line at x=64
            pygame.draw.line(main_display, (100, 100, 100), (64, 0), (64, 128), 1)
        elif game_mode == "three_player":
            # Draw two vertical dividers for three zones
            pygame.draw.line(main_display, (100, 100, 100), (43, 0), (43, 128), 1)
            pygame.draw.line(main_display, (100, 100, 100), (86, 0), (86, 128), 1)
        elif game_mode == "four_player":
            # Draw three vertical dividers for four zones
            pygame.draw.line(main_display, (100, 100, 100), (32, 0), (32, 128), 1)
            pygame.draw.line(main_display, (100, 100, 100), (64, 0), (64, 128), 1)
            pygame.draw.line(main_display, (100, 100, 100), (96, 0), (96, 128), 1)

        # Render progress bars for countdowns
        def render_progress_bar(player, x, y, width, height):
            """Render progress bar for a player in specified area."""
            countdown_timer_key = f"{player}_countdown_timer"
            countdown_color_key = f"{player}_countdown_color"
            
            if self.data.get(countdown_timer_key) is not None:
                countdown_timer = self.data[countdown_timer_key]
                countdown_color = self.data.get(countdown_color_key, (255, 255, 255))
                # Progress bar grows from bottom to top as countdown progresses
                progress = (2.0 - countdown_timer) / 2.0
                bar_height = int(progress * height)
                if bar_height > 0:
                    pygame.draw.rect(
                        main_display,
                        countdown_color,
                        (x, y + height - bar_height, width, bar_height),
                    )

        if game_mode == "two_player":
            # P1 (left side, x 0-63)
            render_progress_bar("p1", 0, 0, 64, 128)
            # P2 (right side, x 64-127)
            render_progress_bar("p2", 64, 0, 64, 128)
        elif game_mode == "three_player":
            # P1 (left third, x 0-42)
            render_progress_bar("p1", 0, 0, 43, 128)
            # P2 (middle third, x 43-85)
            render_progress_bar("p2", 43, 0, 43, 128)
            # P3 (right third, x 86-127)
            render_progress_bar("p3", 86, 0, 42, 128)
        elif game_mode == "four_player":
            # P1 (left quarter, x 0-31)
            render_progress_bar("p1", 0, 0, 32, 128)
            # P2 (second quarter, x 32-63)
            render_progress_bar("p2", 32, 0, 32, 128)
            # P3 (third quarter, x 64-95)
            render_progress_bar("p3", 64, 0, 32, 128)
            # P4 (right quarter, x 96-127)
            render_progress_bar("p4", 96, 0, 32, 128)

        # Render active dart animations
        for animation in self.dart_animations.values():
            animation.render(main_display)

        # Render "X" marks for ignored darts
        ignored_darts = self.data.get("ignored_darts", [])
        for x, y, rgb in ignored_darts:
            # Render "x" in the dart's color at the dart's position
            x_font = get_font(12)
            x_text = x_font.render("x", False, rgb)
            x_rect = x_text.get_rect(center=(x, y))
            main_display.blit(x_text, x_rect)

        # Render locked colors
        def render_locked_color(player, center_x, center_y, radius=20):
            """Render locked color circle for a player."""
            color_key = f"{player}_color"
            if self.data.get(color_key) is not None:
                color = self.data[color_key]
                pygame.draw.circle(main_display, color, (center_x, center_y), radius)

        if game_mode == "two_player":
            render_locked_color("p1", 32, 64)
            render_locked_color("p2", 96, 64)
        elif game_mode == "three_player":
            # Center vertically in each zone
            render_locked_color("p1", 21, 64)  # Left third center
            render_locked_color("p2", 64, 64)  # Middle third center
            render_locked_color("p3", 107, 64)  # Right third center
        elif game_mode == "four_player":
            # Center vertically in each zone, use smaller radius for narrow zones
            render_locked_color("p1", 16, 64, radius=12)  # Left quarter center
            render_locked_color("p2", 48, 64, radius=12)  # Second quarter center
            render_locked_color("p3", 80, 64, radius=12)  # Third quarter center
            render_locked_color("p4", 112, 64, radius=12)  # Right quarter center

        # Render "vs" fade-in animation if all required players have locked colors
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
        def render_player_label(player, x, y):
            """Render player label if color not locked."""
            color_key = f"{player}_color"
            if self.data.get(color_key) is None:
                label_text = font.render(player, False, (200, 200, 200))
                main_display.blit(label_text, (x, y))

        if game_mode == "two_player":
            render_player_label("p1", 10, 10)
            render_player_label("p2", 100, 10)
        elif game_mode == "three_player":
            # Center labels vertically in each zone
            render_player_label("p1", 15, 60)
            render_player_label("p2", 58, 60)
            render_player_label("p3", 101, 60)
        elif game_mode == "four_player":
            # Center labels vertically in each zone
            render_player_label("p1", 10, 60)
            render_player_label("p2", 42, 60)
            render_player_label("p3", 74, 60)
            render_player_label("p4", 106, 60)

