"""Question state implementation - main gameplay."""

import os
import pygame
from states.base_state import BaseState
from state_constants import RESULT
from dart_colors import get_dart_color, COLOR_RGB
from flag_generator import generate_question
from sprite_animation import SpriteManager


class QuestionState(BaseState):
    """Question state - displays flag image and answer options."""

    # Answer area rectangles (vertical layout)
    TOP_ANSWER_AREA = pygame.Rect(0, 64, 128, 32)  # Top half of bottom area
    BOTTOM_ANSWER_AREA = pygame.Rect(0, 96, 128, 32)  # Bottom half of bottom area

    def __init__(self, sound_manager=None):
        """Initialize question state.

        Args:
            sound_manager: Sound manager instance
        """
        super().__init__()
        self.sound_manager = sound_manager
        self.question_data = None
        self.flag_image = None
        self.start_time = None
        self.answered = False
        self.assets_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"
        )
        # Initialize sprite manager for dart animations
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.sprite_manager = SpriteManager(base_dir)
        # Track active dart animations: dart_index -> DartHitAnimation
        self.dart_animations = {}

    def on_enter(self):
        """Initialize question when entering state."""
        self.answered = False
        self.start_time = None
        self.question_data = None
        self.flag_image = None
        # Clear dart animations when entering new question
        self.dart_animations.clear()

    def update(
        self,
        button_events,
        dart_hits=None,
        active_darts=None,
        state_manager=None,
        dt=None,
    ):
        """Update question state logic."""
        if dart_hits is None:
            dart_hits = []
        if active_darts is None:
            active_darts = []
        if dt is None:
            dt = 1.0 / 60.0

        # Generate question if not already generated
        if self.question_data is None and state_manager:
            try:
                self.question_data = generate_question(self.assets_dir)
                # Load flag image
                flag_path, _, _, _ = self.question_data
                if os.path.exists(flag_path):
                    self.flag_image = pygame.image.load(flag_path).convert()
                else:
                    print(f"Warning: Flag image not found: {flag_path}")
                    self.flag_image = None
                self.start_time = 0.0  # Will be updated each frame
            except Exception as e:
                print(f"Error generating question: {e}")
                self.question_data = None
                self.flag_image = None

        # Keep per-question HUD data (game mode, colors, win counts) up to date
        if state_manager:
            settings = state_manager.get_settings()
            game_mode = settings.get_game_mode()
            self.data["game_mode"] = game_mode
            if game_mode in ["two_player", "three_player", "four_player"]:
                # Player colors
                p1_color, p2_color, p3_color, p4_color = state_manager.get_player_colors()
                self.data["p1_color"] = p1_color
                self.data["p2_color"] = p2_color
                self.data["p3_color"] = p3_color
                self.data["p4_color"] = p4_color
                # Current win counts
                wins = state_manager.get_player_wins()
                self.data["p1_wins"] = wins.get("p1", 0)
                self.data["p2_wins"] = wins.get("p2", 0)
                self.data["p3_wins"] = wins.get("p3", 0)
                self.data["p4_wins"] = wins.get("p4", 0)

        # Update timer
        if self.start_time is not None and not self.answered:
            self.start_time += dt

        # Update active dart animations
        # Track which dart indices are currently active
        active_dart_indices = set()
        
        for dart_index, x, y in active_darts:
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

        # Check for dart hits on answer areas
        if not self.answered and self.question_data and dart_hits:
            flag_path, correct_country, wrong_country, correct_is_left = (
                self.question_data
            )

            for dart_index, x, y in dart_hits:
                # Determine which player hit (for multi-player mode)
                color_name, color_rgb = get_dart_color(dart_index)
                player = None

                if state_manager:
                    settings = state_manager.get_settings()
                    game_mode = settings.get_game_mode()

                    if game_mode in ["two_player", "three_player", "four_player"]:
                        # Identify player by color
                        p1_color, p2_color, p3_color, p4_color = state_manager.get_player_colors()
                        if p1_color and color_rgb == p1_color:
                            player = "p1"
                        elif p2_color and color_rgb == p2_color:
                            player = "p2"
                        elif p3_color and color_rgb == p3_color:
                            player = "p3"
                        elif p4_color and color_rgb == p4_color:
                            player = "p4"
                        # If color doesn't match any player, player stays None (invalid hit)
                    else:
                        # Single player mode - any color is valid
                        player = "p1"

                # Check if hit is in top answer area
                if self.TOP_ANSWER_AREA.collidepoint(x, y):
                    is_correct = correct_is_left
                    selected_answer = (
                        correct_country if correct_is_left else wrong_country
                    )
                # Check if hit is in bottom answer area
                elif self.BOTTOM_ANSWER_AREA.collidepoint(x, y):
                    is_correct = not correct_is_left
                    selected_answer = (
                        wrong_country if correct_is_left else correct_country
                    )
                else:
                    # Hit outside answer areas, ignore
                    continue

                # Record the result
                time_taken = self.start_time if self.start_time is not None else 0.0
                self.data = {
                    "answered": True,
                    "is_correct": is_correct,
                    "player": player,
                    "time_taken": time_taken,
                    "question_data": self.question_data,
                    "selected_answer": selected_answer,
                }
                self.answered = True

                # Play sound
                if self.sound_manager:
                    if is_correct:
                        self.sound_manager.play_sfx("correct")
                    else:
                        self.sound_manager.play_sfx("wrong")

                # Record win/time (only if correct answer)
                if state_manager and is_correct:
                    game_mode = state_manager.get_settings().get_game_mode()
                    if game_mode in ["two_player", "three_player", "four_player"] and player:
                        # Multi-player mode: record win for the player
                        state_manager.record_win(player)
                    elif game_mode == "single":
                        # Single player mode: record time
                        state_manager.record_time(time_taken)

                # Transition to result state
                if state_manager:
                    state_manager.set_state(RESULT)

                break  # Only process first hit

    def render(self, main_display, secondary_display, get_font):
        """Render question state."""
        main_display.fill((20, 20, 40))
        secondary_display.fill((10, 10, 20))

        if not self.question_data:
            # Loading state
            font = get_font(12)
            text = font.render("loading...", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 64))
            main_display.blit(text, text_rect)
            return

        flag_path, correct_country, wrong_country, correct_is_left = (
            self.question_data
        )

        # Render flag image on top half (y: 0-64)
        if self.flag_image:
            # Scale flag to fit within 128x64 area while maintaining aspect ratio
            flag_width, flag_height = self.flag_image.get_size()
            max_width = 128
            max_height = 64
            
            # Calculate scaling to fit
            scale_w = max_width / flag_width
            scale_h = max_height / flag_height
            scale = min(scale_w, scale_h)
            
            new_width = int(flag_width * scale)
            new_height = int(flag_height * scale)
            
            # Scale the image
            scaled_flag = pygame.transform.scale(self.flag_image, (new_width, new_height))
            
            # Center the flag
            flag_x = (128 - new_width) // 2
            flag_y = (64 - new_height) // 2
            main_display.blit(scaled_flag, (flag_x, flag_y))
        else:
            # Fallback if flag image failed to load
            font = get_font(10)
            text = font.render("flag?", False, (255, 255, 255))
            text_rect = text.get_rect(center=(64, 32))
            main_display.blit(text, text_rect)

        # Draw divider line between flag and answers
        pygame.draw.line(main_display, (100, 100, 100), (0, 64), (128, 64), 2)

        # Render answer options on bottom half (y: 64-128)
        # Format country names: lowercase and add spaces
        def format_country_name(name):
            """Format country name for display."""
            # Add spaces before capital letters (for camelCase names)
            formatted = ""
            for i, char in enumerate(name):
                if i > 0 and char.isupper():
                    formatted += " " + char.lower()
                else:
                    formatted += char.lower()
            return formatted

        def calculate_font_size(text, max_width, get_font_func, min_size=4, max_size=12):
            """Calculate appropriate font size to fit text within max_width.
            
            Args:
                text: Text to measure
                max_width: Maximum width in pixels
                get_font_func: Function to get font at given size
                min_size: Minimum font size to try
                max_size: Maximum font size to try
                
            Returns:
                Font object at appropriate size
            """
            # Try sizes from max_size down to min_size
            for size in range(max_size, min_size - 1, -1):
                font = get_font_func(size)
                text_surface = font.render(text, False, (255, 255, 255))
                text_width = text_surface.get_width()
                if text_width <= max_width:
                    return font
            
            # If even min_size doesn't fit, use it anyway
            return get_font_func(min_size)

        # Answer area width: each area is full width (128 pixels)
        # Text is centered horizontally, vertically centered in each area
        # Use full width minus small margin for border (2px border, 1px margin each side)
        max_text_width = 126  # 126 pixels max width for text

        # Both options use the same color (neutral white)
        answer_color = (255, 255, 255)

        # Top answer
        top_country = correct_country if correct_is_left else wrong_country
        top_display = format_country_name(top_country)
        top_font = calculate_font_size(top_display, max_text_width, get_font)
        top_text = top_font.render(top_display, False, answer_color)
        top_rect = top_text.get_rect(center=(64, 80))  # Center of top answer area (y=64+16=80)
        main_display.blit(top_text, top_rect)

        # Draw border around top answer area
        pygame.draw.rect(main_display, (150, 150, 150), self.TOP_ANSWER_AREA, 2)

        # Bottom answer
        bottom_country = wrong_country if correct_is_left else correct_country
        bottom_display = format_country_name(bottom_country)
        bottom_font = calculate_font_size(bottom_display, max_text_width, get_font)
        bottom_text = bottom_font.render(bottom_display, False, answer_color)
        bottom_rect = bottom_text.get_rect(center=(64, 112))  # Center of bottom answer area (y=96+16=112)
        main_display.blit(bottom_text, bottom_rect)

        # Draw border around bottom answer area
        pygame.draw.rect(main_display, (150, 150, 150), self.BOTTOM_ANSWER_AREA, 2)

        # Draw horizontal divider between answers
        pygame.draw.line(main_display, (100, 100, 100), (0, 96), (128, 96), 2)

        # Render active dart animations
        for animation in self.dart_animations.values():
            animation.render(main_display)

        # Render timer and player win counts on secondary display
        if self.start_time is not None:
            # First, render player win counts (multi-player mode) as stacked labels
            game_mode = self.data.get("game_mode", "two_player")
            if game_mode in ["two_player", "three_player", "four_player"]:
                small_font = get_font(6)
                
                def _get_color_name(rgb, default_label):
                    """Map dart RGB to a short color name for labels."""
                    if not rgb:
                        return default_label
                    for name, color_rgb in COLOR_RGB.items():
                        if color_rgb == rgb:
                            display_names = {
                                "red": "red",
                                "yel": "yellow",
                                "gre": "green",
                                "blu": "blue",
                            }
                            return display_names.get(name, name)
                    return default_label

                # Determine which players to display
                players_to_display = []
                if game_mode == "two_player":
                    players_to_display = ["p1", "p2"]
                elif game_mode == "three_player":
                    players_to_display = ["p1", "p2", "p3"]
                elif game_mode == "four_player":
                    players_to_display = ["p1", "p2", "p3", "p4"]

                # Render each player's row
                y_offset = 2
                for player in players_to_display:
                    color = self.data.get(f"{player}_color")
                    wins = self.data.get(f"{player}_wins", 0)
                    player_name = _get_color_name(color, player)
                    
                    label = small_font.render(
                        player_name, False, color if color else (200, 200, 200)
                    )
                    value = small_font.render(
                        str(wins), False, color if color else (200, 200, 200)
                    )
                    secondary_display.blit(label, (2, y_offset))
                    value_x = secondary_display.get_width() - value.get_width() - 2
                    secondary_display.blit(value, (value_x, y_offset))
                    y_offset += 8  # Space between rows

            # Only show timer for single player and 2-player modes
            # Hide timer for 3-4 player modes to save space for win counts
            if game_mode in ["single", "two_player"]:
                time_font = get_font(8)
                time_text = time_font.render(
                    f"{self.start_time:.2f}s", False, (255, 255, 255)
                )
                # Position timer near bottom-right of secondary surface
                timer_y = secondary_display.get_height() - time_font.get_height() - 2
                timer_x = secondary_display.get_width() - time_text.get_width() - 2
                secondary_display.blit(time_text, (timer_x, timer_y))

