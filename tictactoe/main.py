"""
TicTacToe Game Implementation

A strategic variant of TicTacToe where players must hit cells multiple times
to lock them. Only locked cells count towards winning conditions.
"""

import pygame
import sys
import random
import os
from enum import Enum
import numpy as np
import math

from typing import Tuple, List

from pydartsnut import Dartsnut

dartsnut = Dartsnut()


class Player(Enum):
    """Represents the possible players in the game."""

    EMPTY = 0
    X = 1
    O = 2


class GameState(Enum):
    """Represents the current state of the game."""

    TITLE_SCREEN = 0
    PLAYING = 1
    TURN_END = 2
    X_WINS = 3
    O_WINS = 4
    DRAW = 5
    WINNING_ANIMATION = 6
    WINNING_SCREEN = 7


class TicTacToe:
    """Main game class for the TicTacToe variant."""

    # Constants
    BOARD_SIZE = 3
    MAIN_WIDTH = 128
    MAIN_HEIGHT = 128
    SECONDARY_WIDTH = 64
    SECONDARY_HEIGHT = 32
    TOTAL_WIDTH = 128
    TOTAL_HEIGHT = 160
    HITS_TO_LOCK = 3
    FPS = 60
    SPECIAL_REGION_SIZE = 5  # Visual size
    SPECIAL_REGION_HITBOX_SIZE = 8  # Hitbox size for collision detection
    MULTIPLE_SPECIAL_REGIONS = (
        True  # When True, render special regions on all cells except center
    )

    # Colors
    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    RED = (255, 0, 0)
    BLUE = (0, 0, 255)
    LIGHT_BLUE = (173, 216, 230)
    GREEN = (0, 255, 0)
    GRAY = (149, 149, 149)
    YELLOW = (255, 255, 0)

    # Font sizes
    FONT_SIZE_LARGE = 10
    FONT_SIZE_SMALL = 4
    FONT_SIZE_TINY = 3

    def __init__(self) -> None:
        """Initialize the game with default settings."""
        # Initialize Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((self.TOTAL_WIDTH, self.TOTAL_HEIGHT))
        pygame.display.set_caption("tictactoe")

        # Audio setup
        pygame.mixer.init()
        self._load_audio()
        self.current_music: str = ""

        # Game state
        self.board: List[List[Player]] = [
            [Player.EMPTY for _ in range(self.BOARD_SIZE)]
            for _ in range(self.BOARD_SIZE)
        ]
        self.hit_counts: List[List[int]] = [
            [0 for _ in range(self.BOARD_SIZE)] for _ in range(self.BOARD_SIZE)
        ]
        self.locked_cells: List[List[bool]] = [
            [False for _ in range(self.BOARD_SIZE)] for _ in range(self.BOARD_SIZE)
        ]
        self.current_player = Player.X
        self.game_state = GameState.TITLE_SCREEN
        self.cell_size = (self.MAIN_WIDTH - 2) // self.BOARD_SIZE
        self.hits_this_turn = 0  # Track hits for current player's turn
        self.title_blink_timer = 0  # Timer for blinking "Press A to Start" text
        self.winner = Player.EMPTY  # Track the winner for winning screen

        # Shooting stars for title screen
        self.shooting_stars: List[Tuple[int, int, int, int, int]] = (
            []
        )  # (x, y, speed_x, speed_y, life)
        self.max_shooting_stars = 15
        self.shooting_star_spawn_timer = 0

        # Special region tracking
        # When MULTIPLE_SPECIAL_REGIONS is False: (row, col, x, y) tuple for single region
        # When MULTIPLE_SPECIAL_REGIONS is True: dict mapping (row, col) -> (x, y) for all edge cells
        if self.MULTIPLE_SPECIAL_REGIONS:
            self.special_region: dict = {}  # (row, col) -> (x, y)
        else:
            self.special_region: Tuple[int, int, int, int] = (
                0,
                0,
                0,
                0,
            )  # (row, col, x, y)
        self._initialize_special_region()  # Set initial position

        # Dart tracking for multi-dart single-hit behavior (12 dart slots)
        self.dart_slots: List[Tuple[int, int, bool]] = [
            (0, 0, False) for _ in range(12)
        ]  # Each slot: (x, y, hit_registered)

        # Button state tracking (prevents multiple presses until button is released)
        self.button_was_pressed: dict = {
            "btn_a": False,
            "btn_b": False,
        }  # Track if button was pressed in previous frame

        # Fonts - Using PICO-8 font with antialiasing disabled
        self.font = pygame.font.Font("PICO-8.ttf", self.FONT_SIZE_LARGE)
        self.small_font = pygame.font.Font("PICO-8.ttf", self.FONT_SIZE_SMALL)
        self.tiny_font = pygame.font.Font("PICO-8.ttf", self.FONT_SIZE_TINY)

        # Background image
        self.bg_image = pygame.image.load("bg.png").convert()

        # Title image
        self.title_image = pygame.image.load("title.png").convert_alpha()

        # Debugging
        self.debug = False

        # Dart icons for hits-remaining UI
        try:
            self.dart_img_red = pygame.image.load("dart_red.png").convert_alpha()
            self.dart_img_blue = pygame.image.load("dart_blue.png").convert_alpha()
            # Pre-scale to fit the secondary HUD nicely
            self.DART_ICON_SIZE = (15, 15)
            self.dart_icon_red = pygame.transform.smoothscale(
                self.dart_img_red, self.DART_ICON_SIZE
            )
            self.dart_icon_blue = pygame.transform.smoothscale(
                self.dart_img_blue, self.DART_ICON_SIZE
            )
        except Exception:
            # Fallbacks in case images are missing; will draw triangles instead
            self.dart_img_red = None
            self.dart_img_blue = None
            self.dart_icon_red = None
            self.dart_icon_blue = None

        # Lock animation state
        self.lock_fx_active = False
        self.lock_fx_timer = 0
        self.lock_fx_duration = int(0.5 * self.FPS)
        self.lock_fx_color = self.WHITE
        self.lock_fx_origin = (self.MAIN_WIDTH // 2, self.MAIN_HEIGHT // 2)

        # Special-region non-lock animation state
        self.miss_fx_active = False
        self.miss_fx_timer = 0
        self.miss_fx_duration = int(0.45 * self.FPS)
        self.miss_fx_color = self.YELLOW
        self.miss_fx_origin = (self.MAIN_WIDTH // 2, self.MAIN_HEIGHT // 2)

        # Winning animation state
        self.winning_line: List[Tuple[int, int]] = []
        self.win_anim_timer = 0
        self.win_shake_duration = int(3 * self.FPS)
        self.win_shake_magnitude = 4  # Maximum shake offset in pixels
        self.win_fade_duration = int(0.4 * self.FPS)
        self.win_total_duration = self.win_shake_duration + self.win_fade_duration
        self.win_shake_offset = (0, 0)  # Current shake offset (x, y)
        self.win_fade_alpha = 0  # Current fade alpha (0-255)

        # Winning screen sprite animation (5 seconds)
        self.win_screen_timer = 0
        self.win_screen_duration = int(2 * self.FPS)
        # Preload winning frames for red/blue
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            win_dir = os.path.join(base_dir, "winning")
            self.win_frames_red = [
                self._remove_black_background(
                    pygame.image.load(os.path.join(win_dir, "red", f"{i}.png"))
                )
                for i in range(1, 17)
            ]
            self.win_frames_blue = [
                self._remove_black_background(
                    pygame.image.load(os.path.join(win_dir, "blue", f"{i}.png"))
                )
                for i in range(1, 17)
            ]
        except Exception:
            # If assets are missing, fall back to empty lists; code will draw a colored square
            self.win_frames_red = []
            self.win_frames_blue = []

        # Track previous state for music transitions
        self.prev_state = None

        # Trash talk messages for different scenarios (lowercase for font compatibility)
        self.trash_talk_special_hit = [
            "boom! special!",
            "that's how it's done!",
            "perfect aim!",
            "unstoppable!",
            "domination!",
            "too easy!",
            "outstanding!",
        ]
        self.trash_talk_cell_locked = [
            "locked and loaded!",
            "secured!",
            "mine now!",
            "locked down!",
            "safe and sound!",
            "undisputed!",
            "total control!",
        ]
        self.trash_talk_winning = [
            "victory!",
            "champion!",
            "unbeatable!",
            "legendary!",
            "dominant!",
            "undefeated!",
            "master class!",
        ]

        # Scrolling text state for trash talk
        self.trash_talk_text = ""
        self.trash_talk_scroll_x = 0
        self.trash_talk_scroll_speed = 0.5  # pixels per frame (slowed down 50%)
        self.trash_talk_duration = 0  # frames to display message
        self.trash_talk_duration_max = int(3.0 * self.FPS)  # 3 seconds
        self.trash_talk_font = pygame.font.Font(
            "PICO-8.ttf", 8
        )  # Font for scrolling (doubled from 4)

        # Miss-cross markers when clicking outside cell hit zone
        self.cross_marks: List[Tuple[int, int, int]] = []  # (x, y, remaining_frames)
        self.cross_mark_duration = int(0.33 * self.FPS)

        # Turn-switch (secondary display) animation state
        self.turn_fx_active = False
        self.turn_fx_timer = 0
        self.turn_fx_total = int(0.75 * self.FPS)  # total frames for the whole sequence
        self.turn_fx_segment = max(
            1, int(0.22 * self.FPS)
        )  # each triangle segment duration

    def _log_debug(self, message: str) -> None:
        """Print a debug message if debugging is enabled."""
        if self.debug:
            print(f"[DEBUG] {message}")

    def _remove_black_background(self, image: pygame.Surface) -> pygame.Surface:
        """Remove black background from an image by making black pixels transparent."""
        # Convert to surface with alpha channel
        surface = image.convert_alpha()

        # Set black pixels (RGB close to 0,0,0) to transparent
        # Use a threshold to catch near-black pixels too
        threshold = 30  # Consider pixels with R, G, B all below this as black

        # Process each pixel
        for y in range(surface.get_height()):
            for x in range(surface.get_width()):
                r, g, b, a = surface.get_at((x, y))
                if r < threshold and g < threshold and b < threshold:
                    surface.set_at((x, y), (r, g, b, 0))  # Set alpha to 0

        return surface

    def draw_board(self) -> None:
        """Draw the main game board (128x128)."""
        # Draw background image
        self.screen.blit(self.bg_image, (0, 0))

        # Draw X's and O's with hit count indicators
        self._draw_cells()

        # Draw special region
        self._draw_special_region()

        # Draw "Press A to Continue" if turn has ended
        if self.game_state == GameState.TURN_END:
            self._draw_turn_end_message()

        # Draw lock animation overlay if active
        self._draw_lock_animation()

        # Draw special-miss animation overlay if active
        self._draw_special_miss_animation()

        # Draw miss crosses (and update their timers)
        self._draw_cross_marks()

        # Optional: during winning animation we still show board; overlay is drawn in main loop

    def _draw_grid_lines(self) -> None:
        """Draw the grid lines for the board."""
        for i in range(1, self.BOARD_SIZE):
            # Vertical lines
            line_x = i * (self.cell_size + 1)
            pygame.draw.line(
                self.screen,
                self.WHITE,
                (line_x, 0),
                (line_x, self.MAIN_HEIGHT),
                1,
            )
            # Horizontal lines
            line_y = i * (self.cell_size + 1)
            pygame.draw.line(
                self.screen,
                self.WHITE,
                (0, line_y),
                (self.MAIN_WIDTH, line_y),
                1,
            )

    def _draw_cells(self) -> None:
        """Draw all cells with their current state."""
        for row in range(self.BOARD_SIZE):
            for col in range(self.BOARD_SIZE):
                self._draw_cell(row, col)

    def _draw_cell(self, row: int, col: int) -> None:
        """Draw a single cell with its current state."""
        # Calculate cell position
        cell_x = col * (self.cell_size + 1)
        cell_y = row * (self.cell_size + 1)

        # Apply shake offset if this is a winning tile during animation
        shake_x, shake_y = 0, 0
        if (
            self.game_state == GameState.WINNING_ANIMATION
            and self.winning_line
            and (row, col) in self.winning_line
        ):
            shake_x, shake_y = self.win_shake_offset
            cell_x += shake_x
            cell_y += shake_y

        # Draw rounded rectangle border for each cell
        pygame.draw.rect(
            self.screen,
            self.LIGHT_BLUE,
            (cell_x + 2, cell_y + 2, self.cell_size - 4, self.cell_size - 4),
            width=1,
            border_radius=4,
        )

        # Debug: visualize hit zone (rounded-rectangle area) with semi-transparent overlay
        if self.debug:
            self._draw_hit_zone_debug(cell_x, cell_y)

        # Draw hit count as proportional square
        if self.hit_counts[row][col] > 0 and not self.locked_cells[row][col]:
            self._draw_hit_indicator(row, col, cell_x, cell_y)

        # Draw locked cell as filled square
        if self.locked_cells[row][col]:
            self._draw_locked_cell(row, col, cell_x, cell_y)

    def _draw_hit_indicator(self, row: int, col: int, cell_x: int, cell_y: int) -> None:
        """Draw the hit count indicator for a cell."""
        # Border area: (cell_x + 2, cell_y + 2) with size (self.cell_size - 4, self.cell_size - 4)
        # Inner fillable area (accounting for 1px border): (cell_x + 3, cell_y + 3) with size (self.cell_size - 6, self.cell_size - 6)
        inner_x = cell_x + 3
        inner_y = cell_y + 3
        inner_size = self.cell_size - 6

        # Set specific square sizes based on hit count, but limit to inner area
        square_size = min(self.hit_counts[row][col] * 14, inner_size)

        # Center the square in the inner area
        square_x = inner_x + (inner_size - square_size) // 2
        square_y = inner_y + (inner_size - square_size) // 2

        # Choose color based on player
        color = self._get_player_color(self.board[row][col])

        # Draw the proportional square with rounded corners to match border
        pygame.draw.rect(
            self.screen,
            color,
            (square_x, square_y, square_size, square_size),
            border_radius=3 if square_size >= 6 else 0,
        )

    def _draw_locked_cell(self, row: int, col: int, cell_x: int, cell_y: int) -> None:
        """Draw a locked cell as a filled square."""
        # Border area: (cell_x + 2, cell_y + 2) with size (self.cell_size - 4, self.cell_size - 4)
        # Inner fillable area (accounting for 1px border): (cell_x + 3, cell_y + 3) with size (self.cell_size - 6, self.cell_size - 6)
        inner_x = cell_x + 3
        inner_y = cell_y + 3
        inner_size = self.cell_size - 6

        color = self._get_player_color(self.board[row][col])
        # Draw with rounded corners to match the border
        pygame.draw.rect(
            self.screen,
            color,
            (inner_x, inner_y, inner_size, inner_size),
            border_radius=3,
        )

    def _draw_hit_zone_debug(self, cell_x: int, cell_y: int) -> None:
        """Overlay the cell's hit zone in a distinct semi-transparent color for debugging."""
        rx = cell_x + 2
        ry = cell_y + 2
        rw = self.cell_size - 4
        rh = self.cell_size - 4
        rr = 4

        # Create a temporary surface with alpha channel
        overlay = pygame.Surface((rw, rh), pygame.SRCALPHA)
        debug_color = (0, 255, 0, 64)  # semi-transparent green
        pygame.draw.rect(overlay, debug_color, (0, 0, rw, rh), border_radius=rr)
        self.screen.blit(overlay, (rx, ry))

    def _get_player_color(self, player: Player) -> Tuple[int, int, int]:
        """Get the color associated with a player."""
        if player == Player.X:
            return self.RED
        elif player == Player.O:
            return self.BLUE
        else:
            return self.GRAY

    def _generate_hit_effect_position(self, row: int, col: int) -> Tuple[int, int]:
        """Generate a random position for hit effect within a cell, avoiding center."""
        cell_x = col * (self.cell_size + 1)
        cell_y = row * (self.cell_size + 1)

        # Inner fillable area starts at (cell_x + 3, cell_y + 3) with size (self.cell_size - 6)
        # Special region must fit within this area
        inner_x = cell_x + 3
        inner_y = cell_y + 3
        inner_size = self.cell_size - 6
        max_x = inner_x + inner_size - self.SPECIAL_REGION_HITBOX_SIZE
        max_y = inner_y + inner_size - self.SPECIAL_REGION_HITBOX_SIZE

        # Define center area to avoid (center 10x10 pixels)
        center_x = cell_x + self.cell_size // 2
        center_y = cell_y + self.cell_size // 2
        center_size = 10

        # Generate random position within inner area, retry if too close to center
        max_attempts = 20
        for _ in range(max_attempts):
            x = random.randint(inner_x, max_x)
            y = random.randint(inner_y, max_y)

            # Check if position is not in center area
            if not (
                abs(x - center_x) < center_size // 2
                and abs(y - center_y) < center_size // 2
            ):
                return x, y

        # Fallback: position at inner edge if center avoidance fails
        return inner_x, inner_y

    def _draw_special_region(self) -> None:
        """Draw the special yellow region(s)."""
        if self.MULTIPLE_SPECIAL_REGIONS:
            # Draw special regions on all edge cells
            for (row, col), (x, y) in self.special_region.items():
                pygame.draw.rect(
                    self.screen,
                    self.YELLOW,
                    (x, y, self.SPECIAL_REGION_SIZE, self.SPECIAL_REGION_SIZE),
                    border_radius=3,
                )
        else:
            # Draw single special region
            row, col, x, y = self.special_region
            pygame.draw.rect(
                self.screen,
                self.YELLOW,
                (x, y, self.SPECIAL_REGION_SIZE, self.SPECIAL_REGION_SIZE),
                border_radius=3,
            )

    def _draw_turn_end_message(self) -> None:
        """Draw the 'Press A to Continue' message in the center of the main screen."""
        # Draw the message
        message_font = pygame.font.Font("PICO-8.ttf", 6)
        message_text = message_font.render("Press A to Continue", False, self.WHITE)
        message_rect = message_text.get_rect(
            center=(self.MAIN_WIDTH // 2, self.MAIN_HEIGHT // 2)
        )
        self.screen.blit(message_text, message_rect)

    def _start_lock_animation(self, row: int, col: int) -> None:
        """Start a full-screen animation originating from the locked cell."""
        # Origin in pixel space at center of cell
        origin_x = col * (self.cell_size + 1) + self.cell_size // 2
        origin_y = row * (self.cell_size + 1) + self.cell_size // 2
        self.lock_fx_origin = (origin_x, origin_y)
        self.lock_fx_color = self._get_player_color(self.board[row][col])
        self.lock_fx_active = True
        self.lock_fx_timer = 0

    def _draw_lock_animation(self) -> None:
        """Render the full-screen lock animation overlay if active."""
        if not self.lock_fx_active:
            return

        progress = self.lock_fx_timer / max(1, self.lock_fx_duration)
        progress = max(0.0, min(1.0, progress))

        # Screen tint that fades out
        tint_alpha = int(180 * (1.0 - progress))
        if tint_alpha > 0:
            overlay = pygame.Surface((self.MAIN_WIDTH, self.MAIN_HEIGHT))
            overlay.set_alpha(tint_alpha)
            overlay.fill(self.lock_fx_color)
            self.screen.blit(overlay, (0, 0))

        # Expanding ring from origin
        max_radius = int((self.MAIN_WIDTH + self.MAIN_HEIGHT) * 0.75)
        radius = int(max_radius * progress)
        if radius > 0:
            # Outer bright ring
            pygame.draw.circle(self.screen, self.WHITE, self.lock_fx_origin, radius, 2)
            # Inner colored ring slightly behind
            inner_radius = max(1, radius - 4)
            pygame.draw.circle(
                self.screen, self.lock_fx_color, self.lock_fx_origin, inner_radius, 1
            )

        # Small starburst lines
        if radius > 8:
            for angle in (0, 45, 90, 135, 180, 225, 270, 315):
                # Convert to radians on the fly
                rad = angle * math.pi / 180.0
                x0 = int(self.lock_fx_origin[0] + (radius - 6) * math.cos(rad))
                y0 = int(self.lock_fx_origin[1] + (radius - 6) * math.sin(rad))
                x1 = int(self.lock_fx_origin[0] + (radius + 6) * math.cos(rad))
                y1 = int(self.lock_fx_origin[1] + (radius + 6) * math.sin(rad))
                pygame.draw.line(self.screen, self.WHITE, (x0, y0), (x1, y1), 1)

        self.lock_fx_timer += 1
        if self.lock_fx_timer >= self.lock_fx_duration:
            self.lock_fx_active = False

    def _start_special_miss_animation(self, row: int, col: int) -> None:
        """Start a full-screen animation for special-region hit that doesn't lock."""
        # Origin at the special-hit cell center
        origin_x = col * (self.cell_size + 1) + self.cell_size // 2
        origin_y = row * (self.cell_size + 1) + self.cell_size // 2
        self.miss_fx_origin = (origin_x, origin_y)
        # Use yellow accent to indicate special-region action
        self.miss_fx_color = self.YELLOW
        self.miss_fx_active = True
        self.miss_fx_timer = 0

    def _draw_special_miss_animation(self) -> None:
        """Render the special-miss full-screen animation overlay if active."""
        if not self.miss_fx_active:
            return

        progress = self.miss_fx_timer / max(1, self.miss_fx_duration)
        progress = max(0.0, min(1.0, progress))

        # Radial dark vignette pulse
        pulse = 0.5 + 0.5 * math.sin(progress * math.pi)
        tint_alpha = int(160 * pulse * (1.0 - progress))
        if tint_alpha > 0:
            overlay = pygame.Surface((self.MAIN_WIDTH, self.MAIN_HEIGHT))
            overlay.set_alpha(tint_alpha)
            overlay.fill(self.BLACK)
            self.screen.blit(overlay, (0, 0))

        # Concentric dashed ring in yellow shrinking slightly
        max_radius = int((self.MAIN_WIDTH + self.MAIN_HEIGHT) * 0.6)
        radius = int(max_radius * (0.85 * (1.0 - 0.5 * progress)))
        if radius > 4:
            for i in range(3):
                r = max(2, radius - i * 6)
                color = (
                    min(255, int(self.miss_fx_color[0] * (1.0 - 0.2 * i))),
                    min(255, int(self.miss_fx_color[1] * (1.0 - 0.2 * i))),
                    min(255, int(self.miss_fx_color[2] * (1.0 - 0.2 * i))),
                )
                pygame.draw.circle(self.screen, color, self.miss_fx_origin, r, 1)

        # Short radial rays in yellow
        if radius > 8:
            ray_len = 5 + int(6 * (1.0 - progress))
            for angle in (0, 60, 120, 180, 240, 300):
                rad = angle * math.pi / 180.0
                x0 = int(self.miss_fx_origin[0] + (radius - 8) * math.cos(rad))
                y0 = int(self.miss_fx_origin[1] + (radius - 8) * math.sin(rad))
                x1 = int(
                    self.miss_fx_origin[0] + (radius - 8 + ray_len) * math.cos(rad)
                )
                y1 = int(
                    self.miss_fx_origin[1] + (radius - 8 + ray_len) * math.sin(rad)
                )
                pygame.draw.line(self.screen, self.miss_fx_color, (x0, y0), (x1, y1), 1)

        self.miss_fx_timer += 1
        if self.miss_fx_timer >= self.miss_fx_duration:
            self.miss_fx_active = False

    def _load_audio(self) -> None:
        """Load sound effects and music files from the sounds folder."""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        sounds_dir = os.path.join(base_dir, "sounds")

        # Sound effects
        self.sfx = {
            "button": pygame.mixer.Sound(os.path.join(sounds_dir, "button.mp3")),
            "hit": pygame.mixer.Sound(os.path.join(sounds_dir, "hit.mp3")),
            "special_hit": pygame.mixer.Sound(
                os.path.join(sounds_dir, "special-hit.mp3")
            ),
            "cell_lock": pygame.mixer.Sound(os.path.join(sounds_dir, "cell-lock.mp3")),
            "cell_reduce": pygame.mixer.Sound(
                os.path.join(sounds_dir, "cell-reduce.mp3")
            ),
            "win": pygame.mixer.Sound(os.path.join(sounds_dir, "win.mp3")),
        }

        # Tune default volumes
        for name, snd in self.sfx.items():
            if name in ("button", "hit", "cell_reduce"):
                snd.set_volume(0.35)
            elif name in ("cell_lock", "special_hit"):
                snd.set_volume(0.45)
            elif name == "win":
                snd.set_volume(0.6)

        # Music file paths
        self.music_files = {
            "title": os.path.join(sounds_dir, "title-win-bgm.mp3"),
            "game": os.path.join(sounds_dir, "bgm.mp3"),
        }

    def _play_sfx(self, name: str) -> None:
        """Play a short sound effect by name if available."""
        try:
            s = self.sfx.get(name)
            if s is not None:
                s.play()
        except Exception as e:
            self._log_debug(f"SFX '{name}' failed: {e}")

    def _play_music(self, which: str) -> None:
        """Start looping background music by key ('title' or 'game')."""
        try:
            if self.current_music == which:
                return
            file_path = self.music_files.get(which)
            if not file_path:
                return
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.set_volume(0.4 if which == "game" else 0.35)
            pygame.mixer.music.play(-1)
            self.current_music = which
        except Exception as e:
            self._log_debug(f"Music '{which}' failed: {e}")

    def _fadeout_music(self, ms: int = 600) -> None:
        """Fade out current music track."""
        try:
            pygame.mixer.music.fadeout(ms)
            self.current_music = ""
        except Exception as e:
            self._log_debug(f"Music fadeout failed: {e}")

    def _update_winning_animation(self) -> None:
        """Calculate shake offset and fade alpha for winning tiles animation."""
        if not self.winning_line:
            self.win_shake_offset = (0, 0)
            self.win_fade_alpha = 0
            return

        # Phase 1: Shake effect
        if self.win_anim_timer < self.win_shake_duration:
            # Calculate shake progress (0.0 to 1.0)
            shake_progress = self.win_anim_timer / max(1, self.win_shake_duration)
            # Decay magnitude over time
            remaining_ratio = 1.0 - shake_progress
            magnitude = self.win_shake_magnitude * remaining_ratio

            # Oscillate offset using sin/cos for retro shake effect
            phase = self.win_anim_timer
            offset_x = int(round(magnitude * math.sin(phase * 0.9)))
            offset_y = int(round(magnitude * math.cos(phase * 1.3)))
            self.win_shake_offset = (offset_x, offset_y)
            self.win_fade_alpha = 0
            return

        # Phase 2: Fade out effect
        t2 = self.win_anim_timer - self.win_shake_duration
        fade_progress = t2 / max(1, self.win_fade_duration)
        fade_progress = max(0.0, min(1.0, fade_progress))

        # No shake during fade
        self.win_shake_offset = (0, 0)
        # Increase fade alpha from 0 to 255
        self.win_fade_alpha = int(255 * fade_progress)

    def _draw_winning_animation(self) -> None:
        """Draw fade overlay on winning tiles to make them disappear."""
        if not self.winning_line or self.win_fade_alpha <= 0:
            return

        # Draw fade overlay on winning tiles using background image
        for row, col in self.winning_line:
            cell_x = col * (self.cell_size + 1)
            cell_y = row * (self.cell_size + 1)
            # Extract the cell area from background image
            bg_rect = pygame.Rect(
                cell_x + 2, cell_y + 2, self.cell_size - 4, self.cell_size - 4
            )
            bg_portion = self.bg_image.subsurface(bg_rect)
            # Create overlay with alpha to fade from tile to background
            overlay = pygame.Surface(
                (self.cell_size - 4, self.cell_size - 4), pygame.SRCALPHA
            )
            overlay.blit(bg_portion, (0, 0))
            overlay.set_alpha(self.win_fade_alpha)
            self.screen.blit(overlay, (cell_x + 2, cell_y + 2))

    def _initialize_special_region(self) -> None:
        """Initialize the special region(s) at random positions, excluding center cell."""
        center_row = self.BOARD_SIZE // 2
        center_col = self.BOARD_SIZE // 2

        if self.MULTIPLE_SPECIAL_REGIONS:
            # Initialize special regions on all cells except center
            self.special_region = {}
            for row in range(self.BOARD_SIZE):
                for col in range(self.BOARD_SIZE):
                    if row != center_row or col != center_col:
                        x, y = self._generate_hit_effect_position(row, col)
                        self.special_region[(row, col)] = (x, y)
        else:
            # Keep generating until we get a non-center cell
            while True:
                row = random.randint(0, self.BOARD_SIZE - 1)
                col = random.randint(0, self.BOARD_SIZE - 1)
                if row != center_row or col != center_col:
                    break

            x, y = self._generate_hit_effect_position(row, col)
            self.special_region = (row, col, x, y)

    def _move_special_region(self) -> None:
        """Move the special region(s) to new random positions, excluding center cell."""
        center_row = self.BOARD_SIZE // 2
        center_col = self.BOARD_SIZE // 2

        if self.MULTIPLE_SPECIAL_REGIONS:
            # Move special regions in all edge cells to new positions within their cells
            for row, col in list(self.special_region.keys()):
                x, y = self._generate_hit_effect_position(row, col)
                self.special_region[(row, col)] = (x, y)
        else:
            # Keep generating until we get a non-center cell
            while True:
                row = random.randint(0, self.BOARD_SIZE - 1)
                col = random.randint(0, self.BOARD_SIZE - 1)
                if row != center_row or col != center_col:
                    break

            x, y = self._generate_hit_effect_position(row, col)
            self.special_region = (row, col, x, y)

    def draw_title_screen(self) -> None:
        """Draw the title screen with rainbow colors and blinking text."""
        # Draw background image
        self.screen.blit(self.bg_image, (0, 0))

        # Update and draw shooting stars
        self._update_shooting_stars()
        self._draw_shooting_stars()

        # Calculate rainbow color based on time
        rainbow_color = self._get_rainbow_color()

        # Apply rainbow color to title image
        # Create a tinted version by multiplying with rainbow color
        title_tinted = self.title_image.copy()
        color_overlay = pygame.Surface(self.title_image.get_size(), pygame.SRCALPHA)
        color_overlay.fill((*rainbow_color, 255))  # Include alpha channel
        # Use RGBA multiply to preserve transparency while applying color
        title_tinted.blit(color_overlay, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        # Draw title image centered
        title_rect = title_tinted.get_rect(center=(self.TOTAL_WIDTH // 2, 55))
        self.screen.blit(title_tinted, title_rect)

        # Draw blinking "press a to start" text
        if self.title_blink_timer < 30:  # Blink every 30 frames (0.5 seconds at 60 FPS)
            start_font = pygame.font.Font("PICO-8.ttf", 5)
            start_text = start_font.render("press a to start", False, self.WHITE)
            start_rect = start_text.get_rect(center=(self.TOTAL_WIDTH // 2, 100))
            self.screen.blit(start_text, start_rect)

        # Update blink timer
        self.title_blink_timer = (
            self.title_blink_timer + 1
        ) % 60  # Reset every 60 frames (1 second)

    def draw_winning_screen(self) -> None:
        """Draw the winning screen with winner information and play 5s animation."""
        # Layer 1: Background image (bottom)
        self.screen.blit(self.bg_image, (0, 0))

        # Layer 2: Shooting stars
        self._update_shooting_stars()
        self._draw_shooting_stars()

        # Layer 3: Animation PNG (if available)
        frames = (
            self.win_frames_red if self.winner == Player.X else self.win_frames_blue
        )

        if frames:
            # Choose frame (animate for 5 seconds, then hold last)
            if self.win_screen_timer < self.win_screen_duration:
                total_frames = len(frames)
                progress = self.win_screen_timer / max(1, self.win_screen_duration)
                frame_index = int(progress * total_frames) % total_frames
                frame = frames[frame_index]
            else:
                frame = frames[-1]

            # Scale to full main-screen size and blit over background
            bg_frame = pygame.transform.smoothscale(
                frame, (self.MAIN_WIDTH, self.MAIN_HEIGHT)
            )
            self.screen.blit(bg_frame, (0, 0))

        # Layer 4: Text (top)
        winner_font = pygame.font.Font("PICO-8.ttf", 8)
        winner_text = winner_font.render("the winner is", False, self.WHITE)
        winner_rect = winner_text.get_rect(center=(self.TOTAL_WIDTH // 2, 30))
        self.screen.blit(winner_text, winner_rect)

        if not frames:
            # Fallback: draw colored square representing the winner
            winner_color = self._get_player_color(self.winner)
            square_size = 20
            square_x = (self.TOTAL_WIDTH - square_size) // 2
            square_y = 90
            pygame.draw.rect(
                self.screen,
                winner_color,
                (square_x, square_y, square_size, square_size),
            )

    def _get_rainbow_color(self) -> Tuple[int, int, int]:
        """Generate a rainbow color that cycles through the spectrum."""
        # Use a time-based value to cycle through colors
        time_factor = (pygame.time.get_ticks() // 50) % 360  # Cycle every 18 seconds

        # Convert HSV to RGB (approximate rainbow)
        if time_factor < 60:
            # Red to Yellow
            r, g, b = 255, int(255 * time_factor / 60), 0
        elif time_factor < 120:
            # Yellow to Green
            r, g, b = int(255 * (120 - time_factor) / 60), 255, 0
        elif time_factor < 180:
            # Green to Cyan
            r, g, b = 0, 255, int(255 * (time_factor - 120) / 60)
        elif time_factor < 240:
            # Cyan to Blue
            r, g, b = 0, int(255 * (240 - time_factor) / 60), 255
        elif time_factor < 300:
            # Blue to Magenta
            r, g, b = int(255 * (time_factor - 240) / 60), 0, 255
        else:
            # Magenta to Red
            r, g, b = 255, 0, int(255 * (360 - time_factor) / 60)

        return (r, g, b)

    def _generate_shooting_star(self) -> None:
        """Generate a new shooting star."""
        if len(self.shooting_stars) >= self.max_shooting_stars:
            return

        # Random starting position (from edges of screen)
        edge = random.randint(0, 3)  # 0=top, 1=right, 2=bottom, 3=left

        if edge == 0:  # Top edge
            x = random.randint(0, self.MAIN_WIDTH)
            y = -5
            speed_x = random.randint(-2, 2)
            speed_y = random.randint(1, 3)
        elif edge == 1:  # Right edge
            x = self.MAIN_WIDTH + 5
            y = random.randint(0, self.MAIN_HEIGHT)
            speed_x = random.randint(-3, -1)
            speed_y = random.randint(-2, 2)
        elif edge == 2:  # Bottom edge
            x = random.randint(0, self.MAIN_WIDTH)
            y = self.MAIN_HEIGHT + 5
            speed_x = random.randint(-2, 2)
            speed_y = random.randint(-3, -1)
        else:  # Left edge
            x = -5
            y = random.randint(0, self.MAIN_HEIGHT)
            speed_x = random.randint(1, 3)
            speed_y = random.randint(-2, 2)

        # Random life duration (frames)
        life = random.randint(30, 90)

        self.shooting_stars.append((x, y, speed_x, speed_y, life))

    def _update_shooting_stars(self) -> None:
        """Update shooting star positions and remove expired ones."""
        # Spawn new shooting stars occasionally
        self.shooting_star_spawn_timer += 1
        if self.shooting_star_spawn_timer >= random.randint(7, 20):
            self._generate_shooting_star()
            self.shooting_star_spawn_timer = 0

        # Update existing shooting stars
        updated_stars = []
        for x, y, speed_x, speed_y, life in self.shooting_stars:
            # Update position
            new_x = x + speed_x
            new_y = y + speed_y
            new_life = life - 1

            # Keep star if it's still alive and on screen (with some margin)
            if (
                new_life > 0
                and -10 <= new_x <= self.TOTAL_WIDTH + 10
                and -10 <= new_y <= self.TOTAL_HEIGHT + 10
            ):
                updated_stars.append((new_x, new_y, speed_x, speed_y, new_life))

        self.shooting_stars = updated_stars

    def _draw_shooting_stars(self) -> None:
        """Draw all shooting stars."""
        for x, y, speed_x, speed_y, life in self.shooting_stars:
            # Calculate alpha based on life (fade out)
            alpha = int(255 * (life / 90.0)) if life <= 90 else 255
            alpha = max(0, min(255, alpha))

            # Draw star as a small white pixel with trail
            color = (alpha, alpha, alpha)

            # Draw main star
            pygame.draw.rect(self.screen, color, (int(x), int(y), 1, 1))

            # Draw trail (smaller pixels behind the star)
            trail_length = min(5, life // 10)
            for i in range(1, trail_length + 1):
                trail_x = int(x - speed_x * i)
                trail_y = int(y - speed_y * i)
                trail_alpha = int(alpha * (1.0 - i / trail_length))
                trail_color = (trail_alpha, trail_alpha, trail_alpha)
                pygame.draw.rect(self.screen, trail_color, (trail_x, trail_y, 1, 1))

    def draw_secondary_screen(self) -> None:
        """Draw the secondary screen (64x32) below the main screen."""
        # Draw background image portion for secondary screen
        # Extract a 64x32 region from bg.png (center portion)
        bg_width, bg_height = self.bg_image.get_size()
        center_x = (bg_width - self.SECONDARY_WIDTH) // 2
        center_y = (bg_height - self.SECONDARY_HEIGHT) // 2
        bg_rect = pygame.Rect(
            center_x, center_y, self.SECONDARY_WIDTH, self.SECONDARY_HEIGHT
        )
        bg_portion = self.bg_image.subsurface(bg_rect)
        self.screen.blit(bg_portion, (0, self.MAIN_HEIGHT))

        # Turn-switch animation overlay (runs before UI so it sits behind text)
        self._draw_turn_switch_animation()

        # Draw hits remaining for current player (top left)
        self._draw_hits_remaining()

        # Draw scrolling trash talk (bottom)
        self._draw_scrolling_trash_talk()

    def _draw_hits_remaining(self) -> None:
        """Draw arrows representing hits remaining for current player (top left)."""
        if self.game_state != GameState.PLAYING:
            return

        hits_remaining = 3 - self.hits_this_turn
        color = self.RED if self.current_player == Player.X else self.BLUE
        icon = (
            self.dart_icon_red
            if self.current_player == Player.X
            else self.dart_icon_blue
        )

        # Draw arrows for hits remaining at top left
        for i in range(hits_remaining):
            x = 3 + i * 12  # center x position for each indicator
            x += 10  # shift to the right by 5px
            y_top = self.MAIN_HEIGHT + 1  # Top of secondary screen
            if icon is not None:
                iw, ih = icon.get_size()
                self.screen.blit(icon, (x - iw // 2, y_top))
            else:
                # Fallback: draw triangle if icon not available
                self._draw_up_arrow(x, y_top + 2, color)

    def _draw_up_arrow(self, x: int, y: int, color: Tuple[int, int, int]) -> None:
        """Draw a simple up arrow at the given position."""
        # Draw arrow as a triangle pointing up (smaller for top left)
        points = [
            (x, y + 6),  # Bottom center
            (x - 3, y + 1),  # Bottom left
            (x + 3, y + 1),  # Bottom right
        ]
        pygame.draw.polygon(self.screen, color, points)

    def _draw_scrolling_trash_talk(self) -> None:
        """Draw scrolling trash talk text at the bottom of secondary screen."""
        if not self.trash_talk_text or self.trash_talk_duration <= 0:
            return

        # Bottom of secondary screen (moved up 4px)
        screen_y = self.MAIN_HEIGHT + self.SECONDARY_HEIGHT - 12

        # Render text
        text_surface = self.trash_talk_font.render(
            self.trash_talk_text, False, self.WHITE
        )
        text_width = text_surface.get_width()

        # Calculate scrolling position
        # Start from right edge, scroll left
        text_x = self.SECONDARY_WIDTH - self.trash_talk_scroll_x

        # Draw text - allow it to scroll off left side
        if text_x + text_width > 0:
            self.screen.blit(text_surface, (text_x, screen_y))

        # If text is shorter than screen width, loop it
        if text_width < self.SECONDARY_WIDTH:
            # Calculate loop position
            loop_x = text_x - text_width - 10  # 10 pixel gap
            if loop_x + text_width > 0:
                self.screen.blit(text_surface, (loop_x, screen_y))

    def _start_turn_switch_animation(self) -> None:
        """Initialize the left-to-right dart triangle animation on secondary display."""
        self.turn_fx_active = True
        self.turn_fx_timer = 0

    def _draw_turn_switch_animation(self) -> None:
        """Render and advance the secondary-display turn-switch animation if active."""
        if not self.turn_fx_active:
            return

        # Compute baseline for secondary screen
        base_y = self.MAIN_HEIGHT

        # Subtle sweep behind triangles (from left to right)
        sweep_progress = min(1.0, self.turn_fx_timer / max(1, self.turn_fx_total))
        sweep_x = int((self.SECONDARY_WIDTH + 16) * sweep_progress) - 16
        sweep_rect = pygame.Rect(
            -16, base_y, max(0, sweep_x + 16), self.SECONDARY_HEIGHT
        )
        if sweep_rect.width > 0:
            sweep_overlay = pygame.Surface((sweep_rect.width, sweep_rect.height))
            # Color hints current player
            sweep_color = self.RED if self.current_player == Player.X else self.BLUE
            # Low alpha for subtlety
            sweep_overlay.set_alpha(110)
            sweep_overlay.fill(sweep_color)
            self.screen.blit(sweep_overlay, (sweep_rect.x, sweep_rect.y))

        # Triangle growth one-by-one (3 darts)
        color = self.RED if self.current_player == Player.X else self.BLUE
        for i in range(3):
            # Segment timing with stagger
            start = i * self.turn_fx_segment
            end = start + self.turn_fx_segment
            if self.turn_fx_timer < start:
                continue
            segment_t = (self.turn_fx_timer - start) / max(1, self.turn_fx_segment)
            segment_t = max(0.0, min(1.0, segment_t))

            # Position matches hits UI spacing
            x = 3 + i * 12
            y = base_y + 3

        # Edge flash at the moment the last triangle completes
        last_complete_frame = 3 * self.turn_fx_segment
        if 0 <= self.turn_fx_timer - last_complete_frame < int(0.12 * self.FPS):
            flash_alpha = int(
                120
                * (
                    1.0
                    - (self.turn_fx_timer - last_complete_frame)
                    / max(1, int(0.12 * self.FPS))
                )
            )
            flash_alpha = max(0, min(120, flash_alpha))
            flash = pygame.Surface((self.SECONDARY_WIDTH, 2))
            flash.set_alpha(flash_alpha)
            flash.fill(self.WHITE)
            self.screen.blit(flash, (0, base_y + self.SECONDARY_HEIGHT - 2))

        # Advance timer and stop when done
        self.turn_fx_timer += 1
        if self.turn_fx_timer >= self.turn_fx_total:
            self.turn_fx_active = False

    def _set_trash_talk(self, message_list: List[str]) -> None:
        """Set a random trash talk message from the given list."""
        if message_list:
            self.trash_talk_text = random.choice(message_list)
            self.trash_talk_scroll_x = 0
            self.trash_talk_duration = self.trash_talk_duration_max

    def _update_trash_talk_scroll(self) -> None:
        """Update scrolling animation for trash talk."""
        if self.trash_talk_duration > 0:
            self.trash_talk_duration -= 1
            if self.trash_talk_duration > 0:
                self.trash_talk_scroll_x += self.trash_talk_scroll_speed
                # Reset scroll position when text fully scrolled off for continuous loop
                text_width = self.trash_talk_font.size(self.trash_talk_text)[0]
                if self.trash_talk_scroll_x > self.SECONDARY_WIDTH + text_width + 10:
                    self.trash_talk_scroll_x = 0
            else:
                # Clear text when duration expires
                self.trash_talk_text = ""
                self.trash_talk_scroll_x = 0

    def handle_click(self, pos: Tuple[int, int]) -> None:
        """Handle mouse click on the board."""
        if self.game_state != GameState.PLAYING:
            self._log_debug(f"handle_click ignored: state={self.game_state}")
            return

        x, y = pos
        if not self._is_valid_click_position(x, y):
            self._log_debug(f"handle_click invalid position: x={x}, y={y}")
            return

        row, col = self._get_cell_from_position(x, y)
        self._log_debug(
            f"handle_click accepted: x={x}, y={y} -> row={row}, col={col}, player={self.current_player}"
        )

        # Enforce reduced hit zone: inside the rounded-rectangle border area
        if not self._is_point_in_cell_hit_zone(row, col, x, y):
            self._add_cross_mark(x, y)
            # Count this as a used dart (missed the hit zone)
            self.hits_this_turn += 1
            # End turn if 3 darts have been used
            if self.game_state == GameState.PLAYING and self.hits_this_turn >= 3:
                self.game_state = GameState.TURN_END
                self._log_debug("Turn ended: 3 darts used (including misses)")
            return

        # Handle hit logic (including locked cells)
        self._process_cell_hit(row, col, x, y)

        # Check for winner after each move
        self.check_winner()

        # Switch to turn end state if turn is complete
        if self.game_state == GameState.PLAYING and self.hits_this_turn >= 3:
            self.game_state = GameState.TURN_END
            self._log_debug("Turn ended: 3 hits registered")

    def _is_valid_click_position(self, x: int, y: int) -> bool:
        """Check if the click position is within the board bounds."""
        return 0 <= x < self.MAIN_WIDTH and 0 <= y < self.MAIN_HEIGHT

    def _get_cell_from_position(self, x: int, y: int) -> Tuple[int, int]:
        """Convert screen coordinates to board cell coordinates."""
        col = x // (self.cell_size + 1)
        row = y // (self.cell_size + 1)
        return row, col

    def _is_point_in_cell_hit_zone(self, row: int, col: int, x: int, y: int) -> bool:
        """Pixel-accurate hit test against the exact rounded-rect used for drawing.

        Uses an offscreen alpha surface to draw the rounded rect, then samples the pixel
        at the click coordinate to decide membership. This exactly matches the debug box.
        """
        cell_x = col * (self.cell_size + 1)
        cell_y = row * (self.cell_size + 1)
        rx = cell_x + 2
        ry = cell_y + 2
        rw = self.cell_size - 4
        rh = self.cell_size - 4
        rr = 4

        # Quick bounds check
        if x < rx or x >= rx + rw or y < ry or y >= ry + rh:
            return False

        # Create a tiny surface matching the hit zone and draw the same rounded rect
        surf = pygame.Surface((rw, rh), pygame.SRCALPHA)
        # Fill fully transparent, then draw an opaque shape
        pygame.draw.rect(surf, (255, 255, 255, 255), (0, 0, rw, rh), border_radius=rr)

        # Sample the alpha at the local point
        local_x = x - rx
        local_y = y - ry
        r, g, b, a = surf.get_at((local_x, local_y))
        return a > 0

    def _add_cross_mark(self, x: int, y: int) -> None:
        """Add a temporary cross mark at (x, y) to indicate a miss outside hit zone."""
        self.cross_marks.append((x, y, self.cross_mark_duration))

    def _draw_cross_marks(self) -> None:
        """Draw and update cross marks for misses outside hit zone."""
        updated: List[Tuple[int, int, int]] = []
        for x, y, ttl in self.cross_marks:
            # Draw a small cross centered at (x, y)
            size = 4
            color = self.WHITE
            pygame.draw.line(
                self.screen, color, (x - size, y - size), (x + size, y + size), 1
            )
            pygame.draw.line(
                self.screen, color, (x - size, y + size), (x + size, y - size), 1
            )

            ttl -= 1
            if ttl > 0:
                updated.append((x, y, ttl))
        self.cross_marks = updated

    def _process_cell_hit(self, row: int, col: int, dart_x: int, dart_y: int) -> None:
        """Process a hit on a specific cell."""
        self.hits_this_turn += 1  # Increment hit counter for this turn
        self._log_debug(
            f"_process_cell_hit: row={row}, col={col}, dart=({dart_x},{dart_y}), hits_this_turn={self.hits_this_turn}"
        )

        # Check if cell is locked - if so, count the hit but do nothing else
        if self.locked_cells[row][col]:
            self._log_debug(
                f"Cell locked: row={row}, col={col}, owner={self.board[row][col]}"
            )
            return

        # Check if hitting a special region (precise coordinate check)
        hit_special_region = False
        if self.MULTIPLE_SPECIAL_REGIONS:
            # Check all special regions
            if (row, col) in self.special_region:
                special_x, special_y = self.special_region[(row, col)]
                if (
                    special_x <= dart_x < special_x + self.SPECIAL_REGION_HITBOX_SIZE
                    and special_y
                    <= dart_y
                    < special_y + self.SPECIAL_REGION_HITBOX_SIZE
                ):
                    hit_special_region = True
        else:
            # Check single special region
            special_row, special_col, special_x, special_y = self.special_region
            if (
                row == special_row
                and col == special_col
                and special_x <= dart_x < special_x + self.SPECIAL_REGION_HITBOX_SIZE
                and special_y <= dart_y < special_y + self.SPECIAL_REGION_HITBOX_SIZE
            ):
                hit_special_region = True

        if hit_special_region:
            # Hit a special region - apply special rules
            if self.MULTIPLE_SPECIAL_REGIONS:
                special_x, special_y = self.special_region[(row, col)]
            else:
                _, _, special_x, special_y = self.special_region
            self._log_debug(
                f"Special region HIT at ({dart_x},{dart_y}) in cell r{row}c{col} region=({special_x},{special_y},{self.SPECIAL_REGION_HITBOX_SIZE})"
            )
            self._process_special_region_hit(row, col)
        else:
            # Normal hit processing
            self._log_debug(f"Normal hit at r{row}c{col}")
            self._process_normal_hit(row, col)

        # Move special region(s) only for single-region mode; in multi-region mode, shuffle only at game start
        if not self.MULTIPLE_SPECIAL_REGIONS:
            self._move_special_region()
            self._log_debug(
                f"Special region moved to: r={self.special_region[0]} c={self.special_region[1]} x={self.special_region[2]} y={self.special_region[3]}"
            )

    def _process_normal_hit(self, row: int, col: int) -> None:
        """Process a normal hit on a cell."""
        if self.board[row][col] == Player.EMPTY:
            # Empty cell - claim it
            self.board[row][col] = self.current_player
            self.hit_counts[row][col] = 1
            self._play_sfx("hit")
            self._log_debug(
                f"Claimed empty cell r{row}c{col} for {self.current_player}, hits=1"
            )
        elif self.board[row][col] == self.current_player:
            # Same player hitting their own cell - increment
            self.hit_counts[row][col] += 1
            if self.hit_counts[row][col] >= self.HITS_TO_LOCK:
                self.locked_cells[row][col] = True
                self._start_lock_animation(row, col)
                self._play_sfx("cell_lock")
                self._set_trash_talk(self.trash_talk_cell_locked)
            self._log_debug(
                f"Increment own cell r{row}c{col}: hits={self.hit_counts[row][col]}, locked={self.locked_cells[row][col]}"
            )
            if not self.locked_cells[row][col]:
                self._play_sfx("hit")
        else:
            # Opponent hitting - reduce hit count
            self.hit_counts[row][col] -= 1
            if self.hit_counts[row][col] <= 0:
                # Cell becomes empty
                self.board[row][col] = Player.EMPTY
                self.hit_counts[row][col] = 0
            self._play_sfx("cell_reduce")
            self._log_debug(
                f"Hit opponent cell r{row}c{col}: hits={self.hit_counts[row][col]}, owner={self.board[row][col]}"
            )

    def _process_special_region_hit(self, row: int, col: int) -> None:
        """Process a hit on the special region with special rules."""
        if (
            self.board[row][col] == Player.EMPTY
            or self.board[row][col] == self.current_player
        ):
            # Empty cell or current player's cell - lock it for current player
            self.board[row][col] = self.current_player
            self.hit_counts[row][col] = 3
            self.locked_cells[row][col] = True
            self._start_lock_animation(row, col)
            self._play_sfx("special_hit")
            self._set_trash_talk(self.trash_talk_special_hit)
            self._log_debug(
                f"Special: locked r{row}c{col} for {self.current_player} (hits=3)"
            )
        else:
            # Opponent's cell - calculate new hit count
            opponent_hit_count = self.hit_counts[row][col]
            new_hit_count = 3 - opponent_hit_count

            if new_hit_count > 0:
                # Cell becomes current player's with calculated hit count
                self.board[row][col] = self.current_player
                self.hit_counts[row][col] = new_hit_count
                if new_hit_count >= self.HITS_TO_LOCK:
                    self.locked_cells[row][col] = True
                    self._start_lock_animation(row, col)
                    self._play_sfx("special_hit")
                    self._set_trash_talk(self.trash_talk_special_hit)
                else:
                    # Not locked after calculation -> special miss animation
                    self._start_special_miss_animation(row, col)
                    self._play_sfx("special_hit")
                    self._set_trash_talk(self.trash_talk_special_hit)
                self._log_debug(
                    f"Special: flip r{row}c{col} to {self.current_player}, hits={new_hit_count}, locked={self.locked_cells[row][col]}"
                )
            else:
                # Cell becomes empty -> also not locked
                self.board[row][col] = Player.EMPTY
                self.hit_counts[row][col] = 0
                self._start_special_miss_animation(row, col)
                self._play_sfx("special_hit")
                self._set_trash_talk(self.trash_talk_special_hit)
                self._log_debug(f"Special: r{row}c{col} becomes EMPTY")

    def _switch_player(self) -> None:
        """Switch to the other player."""
        self.current_player = Player.O if self.current_player == Player.X else Player.X
        self.hits_this_turn = 0  # Reset hit counter for new player's turn
        # Kick off secondary-display turn switch animation
        self._start_turn_switch_animation()

    def check_winner(self) -> None:
        """Check if there's a winner or draw - only considers locked cells."""
        # Check rows
        for row in range(self.BOARD_SIZE):
            if self._is_winning_line([(row, col) for col in range(self.BOARD_SIZE)]):
                return

        # Check columns
        for col in range(self.BOARD_SIZE):
            if self._is_winning_line([(row, col) for row in range(self.BOARD_SIZE)]):
                return

        # Check diagonals
        if self._is_winning_line([(i, i) for i in range(self.BOARD_SIZE)]):
            return

        if self._is_winning_line(
            [(i, self.BOARD_SIZE - 1 - i) for i in range(self.BOARD_SIZE)]
        ):
            return

        # Check for draw - all cells must be locked
        if self._is_all_cells_locked():
            self.game_state = GameState.DRAW

    def _is_winning_line(self, positions: List[Tuple[int, int]]) -> bool:
        """Check if a line of positions forms a winning condition."""
        if not all(self.locked_cells[row][col] for row, col in positions):
            return False

        first_player = self.board[positions[0][0]][positions[0][1]]
        if first_player == Player.EMPTY:
            return False

        if all(self.board[row][col] == first_player for row, col in positions):
            self.winner = first_player
            # Save line and start winning animation phase
            self.winning_line = positions
            self.win_anim_timer = 0
            self.game_state = GameState.WINNING_ANIMATION
            self._set_trash_talk(self.trash_talk_winning)
            return True

        return False

    def _is_all_cells_locked(self) -> bool:
        """Check if all cells are locked."""
        return all(
            self.locked_cells[row][col]
            for row in range(self.BOARD_SIZE)
            for col in range(self.BOARD_SIZE)
        )

    def _process_dart_hits(self, dart_hits: List[Tuple[int, int, int]]) -> None:
        """Process event-based dart hits: one hit per (dart_index, x, y)."""
        for dart_index, x, y in dart_hits:
            if dart_index < 0 or dart_index >= 12:
                continue
            if x <= 0 or y <= 0:  # Valid dart position (match previous rule)
                if self.debug:
                    self._log_debug(f"Ignoring invalid dart coords: ({x}, {y})")
                continue
            self.dart_slots[dart_index] = (x, y, True)
            self.handle_click((x, y))

    def _is_button_press_new(self, button_name: str, current_pressed: bool) -> bool:
        """Check if this is a new button press (transition from not pressed to pressed)."""
        return current_pressed and not self.button_was_pressed[button_name]

    def _update_button_states(self, buttons: dict) -> None:
        """Update button state tracking (call this every frame)."""
        for button_name in self.button_was_pressed:
            self.button_was_pressed[button_name] = buttons[button_name]

    def reset_game(self) -> None:
        """Reset the game to initial state."""
        self.board = [
            [Player.EMPTY for _ in range(self.BOARD_SIZE)]
            for _ in range(self.BOARD_SIZE)
        ]
        self.hit_counts = [
            [0 for _ in range(self.BOARD_SIZE)] for _ in range(self.BOARD_SIZE)
        ]
        self.locked_cells = [
            [False for _ in range(self.BOARD_SIZE)] for _ in range(self.BOARD_SIZE)
        ]
        self.current_player = Player.X
        self.game_state = GameState.TITLE_SCREEN
        self.hits_this_turn = 0
        self.title_blink_timer = 0
        # Reset special region structure based on flag
        if self.MULTIPLE_SPECIAL_REGIONS:
            self.special_region = {}
        else:
            self.special_region = (0, 0, 0, 0)
        self._initialize_special_region()  # Reset special region position
        self.dart_slots = [(0, 0, False) for _ in range(12)]  # Reset all dart slots
        self.button_was_pressed = {
            "btn_a": False,
            "btn_b": False,
        }  # Reset button state tracking
        # Reset trash talk
        self.trash_talk_text = ""
        self.trash_talk_scroll_x = 0
        self.trash_talk_duration = 0
        # Ensure title music on reset
        self._play_music("title")

    def run(self) -> None:
        """Main game loop."""
        clock = pygame.time.Clock()
        running = True

        while running:
            # Handle background music based on state transitions
            if self.prev_state != self.game_state:
                if self.game_state == GameState.TITLE_SCREEN:
                    self._play_music("title")
                elif self.game_state == GameState.PLAYING:
                    self._play_music("game")
                elif self.game_state == GameState.WINNING_ANIMATION:
                    # Play win stinger and fade out any playing music
                    self._play_sfx("win")
                    self._fadeout_music(800)
                elif self.game_state == GameState.WINNING_SCREEN:
                    # Reset winning screen timer on entry and play title music
                    self.win_screen_timer = 0
                    self._play_music("title")
                self.prev_state = self.game_state

            dart_hits = dartsnut.get_dart_hits()
            if self.debug and dart_hits:
                self._log_debug(f"Dart hits: {dart_hits}")

            if self.game_state == GameState.PLAYING:
                self._process_dart_hits(dart_hits)

            buttons = dartsnut.get_buttons()
            if self.debug and (buttons.get("btn_a") or buttons.get("btn_b")):
                self._log_debug(
                    f"Buttons: A={buttons.get('btn_a')}, B={buttons.get('btn_b')}, state={self.game_state}"
                )
            if self._is_button_press_new("btn_a", buttons["btn_a"]):
                self._play_sfx("button")
                if self.game_state == GameState.TITLE_SCREEN:
                    self.game_state = GameState.PLAYING
                    self._log_debug("A pressed: start game -> PLAYING")
                elif self.game_state == GameState.PLAYING:
                    self._switch_player()
                    self._log_debug("A pressed: switch player during PLAYING")
                elif self.game_state == GameState.TURN_END:
                    self._switch_player()
                    self.game_state = GameState.PLAYING
                    self._log_debug("A pressed: end of turn -> switch + PLAYING")
            if self._is_button_press_new("btn_b", buttons["btn_b"]):
                self._play_sfx("button")
                if self.game_state != GameState.TITLE_SCREEN:
                    self.reset_game()  # Reset the game board
                    self.game_state = GameState.TITLE_SCREEN
                    self._log_debug("B pressed: reset -> TITLE_SCREEN")
            for event in pygame.event.get([pygame.QUIT]):
                if event.type == pygame.QUIT:
                    running = False

            # Set clipping rectangle to limit main screen drawing to 128x128
            self.screen.set_clip(pygame.Rect(0, 0, self.MAIN_WIDTH, self.MAIN_HEIGHT))

            # Draw everything based on current state
            if self.game_state == GameState.TITLE_SCREEN:
                self.draw_title_screen()
            elif self.game_state == GameState.WINNING_SCREEN:
                self.draw_winning_screen()
            elif self.game_state == GameState.WINNING_ANIMATION:
                # Calculate shake offset and fade alpha before drawing
                self._update_winning_animation()
                # Draw board (cells will use shake offset)
                self.draw_board()
                # Draw fade overlay on top
                self._draw_winning_animation()
                # Progress animation timeline
                self.win_anim_timer += 1
                if self.win_anim_timer >= self.win_total_duration:
                    self.game_state = GameState.WINNING_SCREEN
            elif self.game_state in [GameState.PLAYING, GameState.TURN_END]:
                self.draw_board()

            # Clear clipping rectangle before drawing secondary screen
            self.screen.set_clip(None)

            # Update secondary display on every frame after main display
            self.draw_secondary_screen()

            # Advance winning screen timer while on winning screen
            if self.game_state == GameState.WINNING_SCREEN:
                self.win_screen_timer += 1

            # Update button state tracking
            self._update_button_states(buttons)

            # Update trash talk scrolling
            self._update_trash_talk_scroll()

            pygame.display.flip()
            dartsnut.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
            )
            clock.tick(self.FPS)


def main() -> None:
    """Main function to start the game."""
    game = TicTacToe()
    game.run()


if __name__ == "__main__":
    main()
