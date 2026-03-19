import asyncio
import math
import os
import sys
import random
import numpy as np
from typing import List, Tuple

import pygame

from settings import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    TITLE_IMAGE,
    SCOREBOARD_IMAGE,
    HOSTAGE_IMAGE,
    HELP_IMAGE,
    SCORE_DIGIT_IMAGES,
    BAD_GUY_IMAGES,
    NUM_BAD_GUYS,
    ASSETS_DIR,
)
from constants import RELOAD_HIT_THRESHOLD, RELOAD_DELAY_FRAMES, RELOAD_DELAY_SECONDS
from sprites import BadGuy, Boss
from stage import StageManager
from input_handler import InputHandler

# Keep compatibility with existing pixeldarts module used for input/output
sys.path.append(".")
from pydartsnut import Dartsnut  # type: ignore

engine = Dartsnut()

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))


class Game:
    def __init__(self) -> None:
        pygame.init()
        # Initialize audio mixer (guarded)
        self.audio_ready = False
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.audio_ready = True
        except Exception as e:
            print(f"Audio init failed: {e}")
        self.clock = pygame.time.Clock()
        # Logical screen surface (matching original 128x160)
        self.screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        # Optional window for local debug/view
        self.window = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Saving the Hostage")

        self.title = pygame.image.load(TITLE_IMAGE).convert()
        self.scoreboard = pygame.image.load(SCOREBOARD_IMAGE).convert()
        self.hostage = pygame.image.load(HOSTAGE_IMAGE).convert_alpha()
        # Scale hostage sprite to 1.5x
        _hx, _hy = self.hostage.get_size()
        self.hostage = pygame.transform.scale(
            self.hostage, (int(_hx * 1.5), int(_hy * 1.5))
        )
        self.help = pygame.image.load(HELP_IMAGE).convert_alpha()
        self.digits = [pygame.image.load(p).convert_alpha() for p in SCORE_DIGIT_IMAGES]

        # Load Micro5.ttf font for text display
        self.font = pygame.font.Font(f"{CURRENT_DIR}/Micro5.ttf", 16)

        # Initialize stage manager
        self.stage_manager = StageManager()
        # Load enemy sheets with hurt frames
        self.bad_sheets: List[Tuple[pygame.Surface, pygame.Surface, pygame.Surface]] = (
            []
        )
        for i, (dead, alive) in enumerate(BAD_GUY_IMAGES):
            hurt_path = os.path.join(ASSETS_DIR, str(i), "Hurt.png")
            hurt_sheet = None
            if os.path.exists(hurt_path):
                hurt_sheet = pygame.image.load(hurt_path).convert_alpha()
            self.bad_sheets.append(
                (
                    pygame.image.load(dead).convert_alpha(),
                    pygame.image.load(alive).convert_alpha(),
                    hurt_sheet,
                )
            )

        self.bad_guys = pygame.sprite.Group()
        # Don't create enemies initially - they will be created dynamically as needed

        self.game_state = 0  # 0: title, 1: gameplay, 2: celebration, 3: stage intro
        self.animate_index = 0
        self.scores = [0, 0]
        self.running = True

        # Animation variables for "Press A to continue" text
        self.text_animation_timer = 0
        self.text_visible = True

        # Hostage position (fixed during gameplay)
        self.hostage_x = 0
        self.hostage_y = 0
        self._hostage_fx = 0.0  # float position for smooth movement
        self._hostage_fy = 0.0
        self._hostage_vx = 0.0
        self._hostage_vy = 0.0
        self._hostage_speed = 0.6  # pixels per frame
        self._hostage_move_enabled = False
        self.hostage_position_set = False

        # Enemy tracking
        self.total_enemies_spawned = 0
        self.enemy_limit_reached = False
        self.enemies_can_spawn = False  # Control when enemies can start spawning
        self.next_spawn_time = 0  # Frame when next enemy should spawn

        # Visual effects
        self.hit_effect_timer = 0
        self.miss_effect_timer = 0
        self.hit_effect_duration = 15  # frames (reduced from 20)
        self.miss_effect_duration = 10  # frames (reduced from 15)

        # Hit location tracking
        self.hit_x = 0
        self.hit_y = 0
        self.miss_x = 0
        self.miss_y = 0

        # Full screen hit effects
        self.screen_hit_effect_timer = 0
        self.screen_hit_effect_duration = 30  # frames (increased for more visibility)
        self.screen_hit_type = "none"  # "head", "body", "limbs", "none"
        self.screen_hit_intensity = 0.0  # 0.0 to 1.0

        # Shot type display
        self.shot_type_display_timer = 0
        self.shot_type_display_duration = 60  # frames (2 seconds at 30 FPS)
        self.shot_type_text = ""

        # Screen shake
        self.screen_shake_x = 0
        self.screen_shake_y = 0
        self.shake_timer = 0
        self.shake_intensity = 0

        # Debug visualization
        self.show_hit_zones = False

        # Hit tracking for reload system
        self.hits_received = 0  # Total hits received by player
        self.reload_active = False  # Whether reload sequence is active
        self.reload_timer = 0  # Timer for reload countdown
        self.reload_countdown = 0  # Current countdown number to display

        # Stage opening animation
        self.stage_opening_active = False
        self.stage_opening_timer = 0
        self.stage_opening_duration = (
            120  # 4 seconds at 30 FPS (1s intro + 3s countdown)
        )
        self.countdown_timer = 0
        self.countdown_duration = 30  # 1 second per countdown number

        # Background scrolling control
        self.background_scrolling_enabled = False

        # Retro effects for stage opening
        self.stage_flash_timer = 0
        self.stage_pulse_timer = 0

        # Help prompt timing (show for 1s every 5s)
        self.help_timer = 0
        self.help_interval_frames = 150  # 5 seconds at 30 FPS
        self.help_visible_frames = 30  # 1 second at 30 FPS

        # Celebration state (2 = celebration)
        self.celebration_active = False
        self.celebration_timer = 0
        self.celebration_duration = FPS * 5
        self.fireworks: list[tuple[int, int, int, int, int]] = (
            []
        )  # x,y,age,max_age,color_idx
        self.winner_text = ""

        # Boss HP bar animation state
        self.boss_bar_active = False
        self.boss_bar_fill = 0.0  # 0.0..1.0 displayed ratio for appear animation

        # Stage introduction screen
        self.stage_intro_active = False
        self.stage_intro_timer = 0
        self.stage_intro_duration = (
            150  # Base duration, will be extended after hostage lands
        )
        self.stage_intro_hostage_landed_timer = 0
        self.stage_intro_wait_after_landing = 150  # 5 seconds after hostage lands
        self.stage_intro_current_stage = 0
        self.stage_intro_scroll_position = 0.0
        self.stage_intro_scroll_speed = 4.0  # pixels per frame
        self.stage_intro_backgrounds = []

        # Hostage drop animation during final stage
        self.stage_intro_hostage_dropping = False
        self.stage_intro_hostage_x = 0.0
        self.stage_intro_hostage_y = 0.0
        self.stage_intro_hostage_vy = 0.0  # vertical velocity
        self.stage_intro_hostage_gravity = 0.8  # gravity acceleration
        self.stage_intro_hostage_target_x = 30.0
        self.stage_intro_hostage_target_y = 60.0
        self.stage_intro_hostage_landed = False
        self.stage_intro_hostage_jump_timer = 0
        self.stage_intro_hostage_jump_duration = 60  # 2 seconds of jumping
        self.stage_intro_help_shake_timer = 0
        self.stage_intro_help_shake_duration = 90  # 3 seconds of shaking
        self.stage_intro_help_shake_intensity = 2

        self._load_stage_intro_backgrounds()

        # Load sounds
        self._load_audio_assets()
        # Start background music (loop). Safe if audio not available.
        self._start_music()

        # Input handler for dart debouncing
        self.input_handler = InputHandler(engine)

    def _load_stage_intro_backgrounds(self) -> None:
        """Load all stage backgrounds and create a combined side-by-side image."""
        self.stage_intro_backgrounds = []
        stage_count = self.stage_manager.get_stage_count()

        # Load individual backgrounds
        individual_backgrounds = []
        for i in range(stage_count):
            stage = self.stage_manager.stages[i]
            try:
                # Load the background image
                background = pygame.image.load(stage.background_path).convert()

                # Scale to fit 128x128 without cropping
                if background.get_size() != (128, 128):
                    # Scale the entire image to fit 128x128, maintaining aspect ratio
                    background = pygame.transform.scale(background, (128, 128))

                individual_backgrounds.append(background)
                print(f"Loaded stage intro background {i}: {stage.background_path}")
            except Exception as e:
                print(f"Failed to load stage intro background {i}: {e}")
                # Create a fallback black background
                fallback = pygame.Surface((128, 128))
                fallback.fill((0, 0, 0))
                individual_backgrounds.append(fallback)

        # Create a combined image with all stages side by side
        if individual_backgrounds:
            combined_width = 128 * stage_count
            combined_height = 128
            self.stage_intro_combined_background = pygame.Surface(
                (combined_width, combined_height)
            )

            # Blit each stage background side by side in reverse order (6-5-4-3-2-1-0)
            for i, background in enumerate(individual_backgrounds):
                # Reverse the order: stage 0 goes to position 5, stage 1 goes to position 4, etc.
                reverse_index = stage_count - 1 - i
                x_offset = reverse_index * 128
                self.stage_intro_combined_background.blit(background, (x_offset, 0))

            print(
                f"Created combined stage intro background: {combined_width}x{combined_height}"
            )

            # Store the combined background as the main background
            self.stage_intro_backgrounds = [self.stage_intro_combined_background]
        else:
            # Fallback if no backgrounds loaded
            fallback = pygame.Surface((128, 128))
            fallback.fill((0, 0, 0))
            self.stage_intro_backgrounds = [fallback]

    def create_new_enemy(self) -> bool:
        """Create a new enemy if we haven't reached the limit."""
        if not self.enemies_can_spawn:
            return False
        current_stage = self.stage_manager.get_current_stage()
        limit = current_stage.enemy_limit
        if self.total_enemies_spawned >= limit:
            self.enemy_limit_reached = True
            return False

        # Stage 5: spawn Boss only
        if current_stage.stage_id == 5:
            enemy = Boss(self.stage_manager, self)
            enemy.movement_speed = current_stage.enemy_speed
        else:
            # Create random enemy from pool
            dead, alive, hurt = self.bad_sheets[
                random.randint(0, len(self.bad_sheets) - 1)
            ]
            enemy = BadGuy(
                dead, alive, hurt, self.stage_manager, self, current_stage.enemy_speed
            )
        enemy.state = 0  # Start in wait state at spawn position
        enemy.frame_index = 0
        enemy.spawn_delay = 0  # No delay for dynamically created enemies
        enemy.wait_timer = current_stage.wait_time
        enemy.animation_timer = 0
        enemy.show_hit_zones = self.show_hit_zones  # Set debug visualization

        # Position at spawn point
        enemy._apply_stage_scaling()
        enemy._randomize_spawn()

        self.bad_guys.add(enemy)
        self.total_enemies_spawned += 1

        if self.total_enemies_spawned >= limit:
            self.enemy_limit_reached = True

        return True

    def _load_audio_assets(self) -> None:
        """Load sound effects and prepare music."""
        self.sfx_headshot = None
        self.sfx_body_hits: list = []
        self.sfx_limb = None
        self.sfx_hostage = None
        self.sfx_point = None
        self.sfx_countdown = None
        self.music_path = os.path.join(CURRENT_DIR, "sounds", "bmg.mp3")

        if not self.audio_ready:
            return

        def _load_sound(filename: str):
            try:
                snd = pygame.mixer.Sound(os.path.join(CURRENT_DIR, "sounds", filename))
                snd.set_volume(0.6)
                return snd
            except Exception as e:
                print(f"Failed to load sound {filename}: {e}")
                return None

        # Individual SFX
        self.sfx_headshot = _load_sound("headshot.MP3")
        self.sfx_limb = _load_sound("limb-shot.mp3")
        self.sfx_hostage = _load_sound("hostage-hit.mp3")
        self.sfx_point = _load_sound("point.mp3")
        self.sfx_countdown = _load_sound("countdown.mp3")

        # Multiple body hit variants
        b1 = _load_sound("body-hit1.mp3")
        b2 = _load_sound("body-hit2.mp3")
        self.sfx_body_hits = [s for s in [b1, b2] if s is not None]

    def _play_sfx(self, sound_obj) -> None:
        if self.audio_ready and sound_obj is not None:
            try:
                sound_obj.play()
            except Exception as e:
                print(f"SFX play failed: {e}")

    def _start_music(self) -> None:
        if not self.audio_ready:
            return
        try:
            # Do not restart if already playing
            if pygame.mixer.music.get_busy():
                return
            pygame.mixer.music.load(self.music_path)
            pygame.mixer.music.set_volume(0.5)
            pygame.mixer.music.play(-1)
        except Exception as e:
            print(f"Music start failed: {e}")

    def _stop_music(self) -> None:
        if not self.audio_ready:
            return
        try:
            pygame.mixer.music.fadeout(400)
        except Exception as e:
            print(f"Music stop failed: {e}")

    def _handle_enemy_spawning(self) -> None:
        """Handle dynamic enemy spawning every second until limit is reached."""
        if not self.enemies_can_spawn or self.enemy_limit_reached:
            return

        # Get current stage spawn interval
        current_stage = self.stage_manager.get_current_stage()
        spawn_interval = current_stage.spawn_interval

        # Check if it's time to spawn the next enemy
        if self.total_enemies_spawned == 0:
            # First enemy always spawns after 1 second (30 frames), regardless of stage spawn interval
            if self.next_spawn_time <= 0:
                self.create_new_enemy()
                self.next_spawn_time = 30  # First enemy in 1 second
        else:
            # Subsequent enemies spawn every spawn_interval frames
            if self.next_spawn_time <= 0:
                self.create_new_enemy()
                self.next_spawn_time = spawn_interval

        # Count down to next spawn
        if self.next_spawn_time > 0:
            self.next_spawn_time -= 1

    def _blit_scores(self) -> None:
        self.screen.blit(self.scoreboard, (0, 128))
        s0, s1 = self.scores

        # Use digit images for scores 0-99
        if s0 <= 99:
            d0 = max(0, min(99, s0))
            self.screen.blit(self.digits[d0 // 10], (5, 136))
            self.screen.blit(self.digits[d0 % 10], (15, 136))
        else:
            # Use font rendering for scores over 99
            score_text = str(s0)
            score_surface = self.font.render(score_text, False, (255, 255, 255))
            # Scale down the font for scores over 99
            scaled_score = pygame.transform.scale(
                score_surface,
                (
                    int(score_surface.get_width() * 0.6),
                    int(score_surface.get_height() * 0.6),
                ),
            )
            self.screen.blit(scaled_score, (5, 136))

        if s1 <= 99:
            d1 = max(0, min(99, s1))
            self.screen.blit(self.digits[d1 // 10], (40, 136))
            self.screen.blit(self.digits[d1 % 10], (50, 136))
        else:
            # Use font rendering for scores over 99
            score_text = str(s1)
            score_surface = self.font.render(score_text, False, (255, 255, 255))
            # Scale down the font for scores over 99
            scaled_score = pygame.transform.scale(
                score_surface,
                (
                    int(score_surface.get_width() * 0.6),
                    int(score_surface.get_height() * 0.6),
                ),
            )
            self.screen.blit(scaled_score, (40, 136))

    def _draw_press_a_text(self) -> None:
        """Draw animated 'Press A to continue' text on the title screen."""
        if self.text_visible:
            text_surface = self.font.render(
                "Press A to continue", False, (255, 255, 255)
            )
            # Center the text horizontally and position it in the lower part of the screen
            text_rect = text_surface.get_rect()
            text_x = (SCREEN_WIDTH - text_rect.width) // 2
            text_y = SCREEN_HEIGHT - 70  # Position in lower part of screen
            self.screen.blit(text_surface, (text_x, text_y))

    def _draw_hit_effect(self) -> None:
        """Draw slick retro hit effect with particles and impact ring."""
        if self.hit_effect_timer > 0:
            progress = 1.0 - (self.hit_effect_timer / self.hit_effect_duration)

            # Create impact ring that expands outward (optimized)
            ring_radius = int(progress * 25)  # Reduced from 30
            if ring_radius > 0:
                # Draw expanding ring (reduced to 2 rings)
                for i in range(2):  # Reduced from 3
                    radius = ring_radius - (i * 10)  # Increased spacing
                    if radius > 0:
                        alpha = int(
                            200 * (1.0 - progress) * (1.0 - i * 0.4)
                        )  # Reduced alpha
                        color = (
                            (255, 255, 0) if i == 0 else (255, 180, 0)
                        )  # Simplified colors
                        self._draw_circle_outline(
                            self.hit_x, self.hit_y, radius, color, alpha
                        )

            # Draw particles radiating outward (optimized)
            particle_count = 6  # Reduced from 8
            for i in range(particle_count):
                angle = (i / particle_count) * 2 * 3.14159
                distance = progress * 20  # Reduced from 25
                # Use simple trigonometry instead of Vector2 for better performance
                px = int(self.hit_x + distance * math.cos(angle))
                py = int(self.hit_y + distance * math.sin(angle))

                # Draw particle
                particle_size = max(1, int(2 * (1.0 - progress)))  # Reduced from 3
                alpha = int(200 * (1.0 - progress))  # Reduced from 255
                self._draw_circle_filled(px, py, particle_size, (255, 255, 255), alpha)

            # Draw hit crosshair
            crosshair_size = int(8 * (1.0 - progress))
            if crosshair_size > 0:
                self._draw_crosshair(
                    self.hit_x,
                    self.hit_y,
                    crosshair_size,
                    (255, 255, 255),
                    int(255 * (1.0 - progress)),
                )

    def _draw_miss_effect(self) -> None:
        """Draw slick retro miss effect with ripple."""
        if self.miss_effect_timer > 0:
            progress = 1.0 - (self.miss_effect_timer / self.miss_effect_duration)

            # Draw ripple effect
            ripple_radius = int(progress * 20)
            if ripple_radius > 0:
                alpha = int(128 * (1.0 - progress))
                self._draw_circle_outline(
                    self.miss_x, self.miss_y, ripple_radius, (255, 100, 100), alpha
                )

            # Draw "X" mark at miss location
            x_size = int(6 * (1.0 - progress))
            if x_size > 0:
                alpha = int(255 * (1.0 - progress))
                self._draw_x_mark(self.miss_x, self.miss_y, x_size, (255, 0, 0), alpha)

    def _draw_screen_hit_effect(self) -> None:
        """Draw full screen hit effect with intensity based on hit type."""
        if self.screen_hit_effect_timer <= 0 or self.screen_hit_type == "none":
            return

        progress = 1.0 - (
            self.screen_hit_effect_timer / self.screen_hit_effect_duration
        )

        # Debug output
        if self.screen_hit_effect_timer == self.screen_hit_effect_duration:
            print(
                f"Screen hit effect triggered: {self.screen_hit_type}, intensity: {self.screen_hit_intensity}"
            )

        # Only draw effects for headshots
        if self.screen_hit_type == "head":
            self._draw_headshot_effect(progress)

    def _draw_headshot_effect(self, progress: float) -> None:
        """Draw intense headshot effect - red flash with white burst."""
        # Intense red flash - constrained to 128x128 gameplay area
        flash_alpha = int(255 * (1.0 - progress) * self.screen_hit_intensity)
        if flash_alpha > 0:
            flash_surface = pygame.Surface((128, 128))
            flash_surface.set_alpha(flash_alpha)
            flash_surface.fill((255, 0, 0))  # Bright red
            self.screen.blit(flash_surface, (0, 0))

        # White burst effect - constrained to 128x128 gameplay area
        burst_alpha = int(200 * (1.0 - progress) * self.screen_hit_intensity)
        if burst_alpha > 0:
            burst_surface = pygame.Surface((128, 128))
            burst_surface.set_alpha(burst_alpha)
            burst_surface.fill((255, 255, 255))  # White
            self.screen.blit(burst_surface, (0, 0))

    def _draw_shot_type_display(self) -> None:
        """Draw shot type text on screen during hit animation."""
        if self.shot_type_display_timer <= 0 or not self.shot_type_text:
            return

        # Calculate progress for fade effect
        progress = 1.0 - (
            self.shot_type_display_timer / self.shot_type_display_duration
        )

        # Create text surface with larger font
        # Scale up the text for bigger impact
        base_text = self.font.render(self.shot_type_text, False, (255, 255, 255))
        base_rect = base_text.get_rect()

        # Scale up the text (2x size)
        scale_factor = 2.0
        text_surface = pygame.transform.scale(
            base_text,
            (int(base_rect.width * scale_factor), int(base_rect.height * scale_factor)),
        )
        text_rect = text_surface.get_rect()

        # Position at center of gameplay area (lower than before)
        text_x = (128 - text_rect.width) // 2
        text_y = 50  # Moved down from 10

        # Add alpha fade effect
        alpha = int(255 * (1.0 - progress * 0.5))  # Fade out in second half
        if alpha > 0:
            # Create a surface with alpha
            display_surface = pygame.Surface(text_rect.size, pygame.SRCALPHA)
            display_surface.set_alpha(alpha)
            display_surface.blit(text_surface, (0, 0))
            self.screen.blit(display_surface, (text_x, text_y))

    def _draw_reload_effect(self) -> None:
        """Draw full-screen reload effect with countdown."""
        if not self.reload_active:
            return

        # Create full-screen overlay
        overlay = pygame.Surface((128, 128))
        overlay.set_alpha(200)  # Semi-transparent dark overlay
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Draw "RELOAD" text
        reload_text = self.font.render("RELOAD", False, (255, 255, 0))  # Yellow text
        reload_rect = reload_text.get_rect()

        # Scale up the reload text
        scale_factor = 2.0
        scaled_reload_text = pygame.transform.scale(
            reload_text,
            (
                int(reload_rect.width * scale_factor),
                int(reload_rect.height * scale_factor),
            ),
        )
        scaled_reload_rect = scaled_reload_text.get_rect()

        # Center the reload text
        reload_x = (128 - scaled_reload_rect.width) // 2
        reload_y = 30
        self.screen.blit(scaled_reload_text, (reload_x, reload_y))

        # Draw countdown number
        countdown_text = self.font.render(
            str(self.reload_countdown), False, (255, 255, 255)
        )  # White text
        countdown_rect = countdown_text.get_rect()

        # Scale up the countdown number
        countdown_scale = 4.0
        scaled_countdown_text = pygame.transform.scale(
            countdown_text,
            (
                int(countdown_rect.width * countdown_scale),
                int(countdown_rect.height * countdown_scale),
            ),
        )
        scaled_countdown_rect = scaled_countdown_text.get_rect()

        # Center the countdown number
        countdown_x = (128 - scaled_countdown_rect.width) // 2
        countdown_y = 60
        self.screen.blit(scaled_countdown_text, (countdown_x, countdown_y))

    def _draw_circle_outline(self, x, y, radius, color, alpha):
        """Draw a circle outline with alpha."""
        if radius <= 0 or alpha <= 0:
            return
        surface = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(
            surface, (*color, alpha), (radius + 1, radius + 1), radius, 2
        )
        self.screen.blit(surface, (x - radius - 1, y - radius - 1))

    def _draw_circle_filled(self, x, y, radius, color, alpha):
        """Draw a filled circle with alpha."""
        if radius <= 0 or alpha <= 0:
            return
        surface = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*color, alpha), (radius + 1, radius + 1), radius)
        self.screen.blit(surface, (x - radius - 1, y - radius - 1))

    def _draw_crosshair(self, x, y, size, color, alpha):
        """Draw a crosshair with alpha."""
        if size <= 0 or alpha <= 0:
            return
        surface = pygame.Surface((size * 2 + 2, size * 2 + 2), pygame.SRCALPHA)
        center = size + 1
        # Draw crosshair lines
        pygame.draw.line(
            surface,
            (*color, alpha),
            (center - size, center),
            (center + size, center),
            2,
        )
        pygame.draw.line(
            surface,
            (*color, alpha),
            (center, center - size),
            (center, center + size),
            2,
        )
        self.screen.blit(surface, (x - size - 1, y - size - 1))

    def _draw_x_mark(self, x, y, size, color, alpha):
        """Draw an X mark with alpha."""
        if size <= 0 or alpha <= 0:
            return
        surface = pygame.Surface((size * 2 + 2, size * 2 + 2), pygame.SRCALPHA)
        center = size + 1
        # Draw X lines
        pygame.draw.line(
            surface,
            (*color, alpha),
            (center - size, center - size),
            (center + size, center + size),
            3,
        )
        pygame.draw.line(
            surface,
            (*color, alpha),
            (center + size, center - size),
            (center - size, center + size),
            3,
        )
        self.screen.blit(surface, (x - size - 1, y - size - 1))

    def _draw_stage_opening(self) -> None:
        """Draw the retro Street Fighter style stage opening animation.

        NOTE: Display area is 128x128 pixels - all animations must fit within this constraint.
        """
        if not self.stage_opening_active:
            return

        # Calculate progress (0.0 to 1.0)
        progress = self.stage_opening_timer / self.stage_opening_duration

        # Draw retro-style background with scanlines
        self._draw_retro_background(progress)

        # Get current stage info
        current_stage = self.stage_manager.get_current_stage()
        stage_name = (
            "Final Stage"
            if current_stage.stage_id == 5
            else str(current_stage.stage_id).replace("-", " ").title()
        )

        # Draw stage name with retro styling and glow
        self._draw_retro_stage_name(stage_name, progress)

        # Draw countdown with retro effects
        if self.stage_opening_timer >= 30:  # Start countdown after 1 second
            # Start countdown sound once (3s long) when countdown begins
            if not getattr(self, "countdown_sound_played", False):
                self._play_sfx(self.sfx_countdown)
                self.countdown_sound_played = True
            self._draw_retro_countdown(progress)

        # Draw retro border with pulsing effect
        self._draw_retro_border(progress)

        # Draw screen flash if active
        self._draw_retro_flash()

    def _draw_retro_background(self, progress: float) -> None:
        """Draw the actual stage background during countdown (static, no scrolling)."""
        # Get current stage and draw its background (static during countdown)
        current_stage = self.stage_manager.get_current_stage()

        # Draw the stage background without scrolling (show the leftmost part for scrolling stages)
        if hasattr(current_stage, "_is_scrolling") and current_stage._is_scrolling:
            # For scrolling stages, show the leftmost part of the background (static)
            if current_stage._scaled_background is not None:
                # Calculate the leftmost 128 pixels of the scaled background
                source_x = 0
                source_rect = pygame.Rect(
                    source_x, 0, 128, min(128, current_stage._scaled_height)
                )
                static_view = current_stage._scaled_background.subsurface(source_rect)
                self.screen.blit(static_view, (0, 0))
            else:
                # Fallback to regular background
                self.screen.blit(current_stage.background, (0, 0))
        else:
            # For non-scrolling stages, just draw the background normally
            self.screen.blit(current_stage.background, (0, 0))

        # Add a subtle dark overlay that fades out as countdown progresses
        display_width = 128
        display_height = 128
        overlay = pygame.Surface((display_width, display_height))
        overlay.set_alpha(int(120 * (1.0 - progress * 0.7)))  # Fade out more gradually
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

    def _draw_retro_stage_name(self, stage_name: str, progress: float) -> None:
        """Draw stage name with clean retro styling."""
        if stage_name == "Final Stage":
            stage_text = "FINAL STAGE"
        else:
            stage_text = f"STAGE: {stage_name}"

        display_width = 128
        display_height = 128

        # Clean white text without glow
        main_color = (255, 255, 255)  # White

        # Render text at normal size first
        base_text = self.font.render(stage_text, False, main_color)
        base_rect = base_text.get_rect()

        # Scale up the text for bigger impact
        scale_factor = 1.5
        scaled_text = pygame.transform.scale(
            base_text,
            (int(base_rect.width * scale_factor), int(base_rect.height * scale_factor)),
        )
        scaled_rect = scaled_text.get_rect()

        # Draw main text (no glow)
        main_x = (display_width - scaled_rect.width) // 2
        main_y = display_height // 2 - 25

        # Animate stage name (slide in from top)
        stage_y_offset = int(-30 * (1.0 - progress))
        self.screen.blit(scaled_text, (main_x, main_y + stage_y_offset))

    def _draw_retro_countdown(self, progress: float) -> None:
        """Draw countdown with retro effects."""
        countdown_progress = (self.stage_opening_timer - 30) / 90
        countdown_number = max(1, 3 - int(countdown_progress * 3))
        display_width = 128
        display_height = 128

        # Create countdown number with retro styling
        base_countdown_text = self.font.render(
            str(countdown_number), False, (255, 0, 0)
        )
        base_countdown_rect = base_countdown_text.get_rect()

        # Base scale factor to make countdown bigger
        base_scale = 2.0  # Make countdown much bigger

        # Retro scale effect (more dramatic than before)
        pulse_scale = 1.0 + (0.5 * (1.0 - (countdown_progress * 3) % 1.0))
        final_scale = base_scale * pulse_scale

        scaled_text = pygame.transform.scale(
            base_countdown_text,
            (
                int(base_countdown_rect.width * final_scale),
                int(base_countdown_rect.height * final_scale),
            ),
        )
        scaled_rect = scaled_text.get_rect()
        scaled_x = (display_width - scaled_rect.width) // 2
        scaled_y = (display_height - scaled_rect.height) // 2 + 10

        # Draw countdown without glow
        self.screen.blit(scaled_text, (scaled_x, scaled_y))

        # "FIGHT!" text with retro explosion effect
        if countdown_number == 1 and countdown_progress > 0.8:
            self._draw_retro_fight(progress)

    def _draw_retro_fight(self, progress: float) -> None:
        """Draw FIGHT! text with retro explosion effect."""
        base_fight_text = self.font.render("FIGHT!", False, (255, 255, 0))
        base_fight_rect = base_fight_text.get_rect()
        display_width = 128
        display_height = 128

        # Base scale factor to make FIGHT! bigger
        base_scale = 1.2

        # Retro explosion scale
        explosion_progress = (progress - 0.8) * 5  # Last 20% of animation
        explosion_scale = base_scale + explosion_progress * 2.0

        exploded_text = pygame.transform.scale(
            base_fight_text,
            (
                int(base_fight_rect.width * explosion_scale),
                int(base_fight_rect.height * explosion_scale),
            ),
        )
        exploded_rect = exploded_text.get_rect()
        exploded_x = (display_width - exploded_rect.width) // 2
        exploded_y = (display_height - exploded_rect.height) // 2 + 30

        # Add retro glow to FIGHT!
        for offset in range(7, 0, -1):  # More glow layers for bigger text
            glow_text = pygame.transform.scale(
                base_fight_text,
                (
                    int(base_fight_rect.width * (explosion_scale + offset * 0.25)),
                    int(base_fight_rect.height * (explosion_scale + offset * 0.25)),
                ),
            )
            glow_rect = glow_text.get_rect()
            glow_x = (display_width - glow_rect.width) // 2
            glow_y = (display_height - glow_rect.height) // 2 + 30

            # Create glow surface
            glow_surface = pygame.Surface(glow_rect.size)
            glow_surface.set_alpha(90 - offset * 12)
            glow_surface.fill((255, 255, 0))
            self.screen.blit(glow_surface, (glow_x, glow_y))

        self.screen.blit(exploded_text, (exploded_x, exploded_y))

        # Trigger screen flash
        if self.stage_flash_timer == 0:
            self.stage_flash_timer = 15

    def _draw_retro_border(self, progress: float) -> None:
        """Draw retro border with pulsing effect."""
        display_width = 128
        display_height = 128

        # Pulsing border thickness (retro style)
        self.stage_pulse_timer += 1
        pulse_factor = (math.sin(self.stage_pulse_timer * 0.2) + 1) / 2  # 0 to 1
        border_thickness = int(2 + pulse_factor * 2)

        # Retro yellow border
        border_color = (255, 255, 0)

        # Draw animated border
        pygame.draw.rect(
            self.screen, border_color, (0, 0, display_width, border_thickness)
        )
        pygame.draw.rect(
            self.screen,
            border_color,
            (0, display_height - border_thickness, display_width, border_thickness),
        )
        pygame.draw.rect(
            self.screen, border_color, (0, 0, border_thickness, display_height)
        )
        pygame.draw.rect(
            self.screen,
            border_color,
            (display_width - border_thickness, 0, border_thickness, display_height),
        )

    def _draw_retro_flash(self) -> None:
        """Draw retro screen flash effect."""
        if self.stage_flash_timer > 0:
            flash_alpha = int(255 * (self.stage_flash_timer / 15))
            flash_surface = pygame.Surface((128, 128))
            flash_surface.set_alpha(flash_alpha)
            flash_surface.fill((255, 255, 255))
            self.screen.blit(flash_surface, (0, 0))
            self.stage_flash_timer -= 1

    def _check_reload_trigger(self) -> None:
        """Check if reload should be triggered based on hits received."""
        if self.hits_received >= RELOAD_HIT_THRESHOLD and not self.reload_active:
            self._start_reload_sequence()

    def _start_reload_sequence(self) -> None:
        """Start the reload sequence with countdown."""
        self.reload_active = True
        self.reload_timer = RELOAD_DELAY_FRAMES
        self.reload_countdown = RELOAD_DELAY_SECONDS
        print(
            f"Reload triggered! {self.hits_received} hits received. Starting {RELOAD_DELAY_SECONDS} second countdown."
        )

    def _update_reload_sequence(self) -> None:
        """Update the reload sequence countdown."""
        if not self.reload_active:
            return

        self.reload_timer -= 1

        # Update countdown display (show seconds remaining)
        self.reload_countdown = max(
            1, (self.reload_timer + 29) // 30
        )  # Round up to next second

        if self.reload_timer <= 0:
            # Reload sequence complete
            self.reload_active = False
            self.hits_received = 0  # Reset hit counter
            print("Reload complete! Hit counter reset.")

    def _update_effects(self) -> None:
        """Update effect timers and screen shake."""
        if self.hit_effect_timer > 0:
            self.hit_effect_timer -= 1
        if self.miss_effect_timer > 0:
            self.miss_effect_timer -= 1
        if self.screen_hit_effect_timer > 0:
            self.screen_hit_effect_timer -= 1
        if self.shot_type_display_timer > 0:
            self.shot_type_display_timer -= 1

        # Update reload sequence
        self._update_reload_sequence()

        # Update stage opening animation
        if self.stage_opening_active:
            self.stage_opening_timer += 1
            if self.stage_opening_timer >= self.stage_opening_duration:
                self.stage_opening_active = False
                self.enemies_can_spawn = True  # Enable enemy spawning after opening
                self.background_scrolling_enabled = (
                    True  # Enable background scrolling after countdown
                )
                print("Stage opening complete, starting gameplay!")

        # Update screen shake (optimized)
        if self.shake_timer > 0:
            self.shake_timer -= 1
            # Random shake offset (only update every other frame for performance)
            if self.shake_timer % 2 == 0:
                self.screen_shake_x = random.randint(
                    -self.shake_intensity, self.shake_intensity
                )
                self.screen_shake_y = random.randint(
                    -self.shake_intensity, self.shake_intensity
                )
        else:
            self.screen_shake_x = 0
            self.screen_shake_y = 0

        # Update help timer during gameplay
        if self.game_state == 1:
            self.help_timer = (self.help_timer + 1) % self.help_interval_frames

    def _set_hostage_position(self) -> None:
        """Set the hostage position for the current stage."""
        current_stage = self.stage_manager.get_current_stage()
        self.hostage_x, self.hostage_y = current_stage.get_random_hostage_spawn()
        self._hostage_fx = float(self.hostage_x)
        self._hostage_fy = float(self.hostage_y)
        # Enable movement only on stage 5
        if current_stage.stage_id == 5:
            self._hostage_move_enabled = True
            # Pick a random unit direction
            import random, math

            angle = random.random() * math.tau
            self._hostage_vx = math.cos(angle) * self._hostage_speed
            self._hostage_vy = math.sin(angle) * self._hostage_speed
        else:
            self._hostage_move_enabled = False
        self.hostage_position_set = True

    def _on_enemy_killed(self) -> None:
        """Called when an enemy is killed. Check if stage should progress."""
        # Count alive enemies (state == 1)
        alive_enemies = sum(1 for enemy in self.bad_guys if enemy.state == 1)

        # Count enemies in death animation (state >= 2)
        dying_enemies = sum(1 for enemy in self.bad_guys if enemy.state >= 2)

        # Count enemies waiting at spawn (visible but not moving)
        waiting_enemies = sum(1 for enemy in self.bad_guys if enemy.state == 0)

        print(
            f"Enemy killed: alive={alive_enemies}, dying={dying_enemies}, waiting={waiting_enemies}, limit_reached={self.enemy_limit_reached}"
        )

        # If enemy limit reached and no enemies are active/visible, progress
        if (
            self.enemy_limit_reached
            and alive_enemies == 0
            and dying_enemies == 0
            and waiting_enemies == 0
        ):
            print("All enemies cleared from screen, progressing to next stage!")
            self._progress_to_next_stage()
        elif self.enemy_limit_reached and (dying_enemies > 0 or waiting_enemies > 0):
            print(
                f"Waiting for {dying_enemies} dying and {waiting_enemies} waiting enemies to clear"
            )

    def _check_stage_completion(self) -> None:
        """Check if stage should be completed (called periodically)."""
        if not self.enemy_limit_reached:
            return

        # Count alive enemies (state == 1)
        alive_enemies = sum(1 for enemy in self.bad_guys if enemy.state == 1)

        # Count enemies in death animation (state >= 2)
        dying_enemies = sum(1 for enemy in self.bad_guys if enemy.state >= 2)

        # Count waiting enemies (state == 0)
        waiting_enemies = sum(1 for enemy in self.bad_guys if enemy.state == 0)

        # Debug output removed

        # If no alive/dying/waiting enemies remain on screen, progress to next stage
        if alive_enemies == 0 and dying_enemies == 0 and waiting_enemies == 0:
            print("Progressing to next stage!")
            self._progress_to_next_stage()

    def _progress_to_next_stage(self) -> None:
        """Progress to the next stage automatically."""
        if self.stage_manager.next_stage():
            print(
                f"Stage completed! Moving to stage {self.stage_manager.get_current_stage().stage_id}"
            )
            self._reset_stage()
            self._start_stage_opening()  # Start stage opening for next stage
        else:
            print("All stages completed! Game finished!")
            # Trigger celebration state
            self._start_celebration()

    def _reset_stage(self) -> None:
        """Reset stage variables for new stage."""
        self.hostage_position_set = False
        self.total_enemies_spawned = 0
        self.enemy_limit_reached = False
        self.enemies_can_spawn = False  # Disable spawning until game starts
        self.background_scrolling_enabled = (
            False  # Disable background scrolling until countdown completes
        )
        # First enemy always spawns after 1 second (30 frames), regardless of stage spawn interval
        self.next_spawn_time = 30
        # Clear all existing enemies
        self.bad_guys.empty()
        # Reset hit tracking for new stage
        self.hits_received = 0
        self.reload_active = False
        self.reload_timer = 0
        self.reload_countdown = 0

    def _start_stage_opening(self) -> None:
        """Start the stage opening animation."""
        self.stage_opening_active = True
        self.stage_opening_timer = 0
        self.countdown_timer = 0
        self.enemies_can_spawn = False  # Disable spawning during opening

        # Preload the stage background to ensure it's available during countdown
        current_stage = self.stage_manager.get_current_stage()
        _ = current_stage.background  # This triggers the background loading

        # Reset retro effects
        self.stage_flash_timer = 0
        self.stage_pulse_timer = 0
        # Reset countdown sound tracker
        self.countdown_last = None
        self.countdown_sound_played = False

    def _start_stage_intro(self) -> None:
        """Start the stage introduction sequence."""
        self.stage_intro_active = True
        self.stage_intro_timer = 0
        self.stage_intro_current_stage = 0

        # Initialize scroll position to start from the rightmost part of the combined image
        if hasattr(self, "stage_intro_combined_background"):
            combined_width = self.stage_intro_combined_background.get_width()
            self.stage_intro_scroll_position = max(
                0, combined_width - 128
            )  # Start showing rightmost 128 pixels
        else:
            self.stage_intro_scroll_position = 0.0

        # Initialize hostage drop animation
        self.stage_intro_hostage_dropping = False
        self.stage_intro_hostage_x = 30.0  # Start at target x position
        self.stage_intro_hostage_y = -50.0  # Start above screen
        self.stage_intro_hostage_vy = 0.0
        self.stage_intro_hostage_landed = False
        self.stage_intro_hostage_jump_timer = 0
        self.stage_intro_help_shake_timer = 0
        self.stage_intro_hostage_landed_timer = 0

        print("Starting stage introduction sequence...")

    def _update_stage_intro(self) -> None:
        """Update the stage introduction sequence with side-by-side scrolling."""
        if not self.stage_intro_active:
            return

        self.stage_intro_timer += 1

        # Update scroll position for continuous right-to-left movement
        if hasattr(self, "stage_intro_combined_background"):
            combined_width = self.stage_intro_combined_background.get_width()

            # Move from right to left continuously
            self.stage_intro_scroll_position -= self.stage_intro_scroll_speed

            # Stop scrolling when we reach the leftmost part (final stage - Stage 6)
            if self.stage_intro_scroll_position <= 0.0:
                self.stage_intro_scroll_position = 0.0

                # Start hostage drop animation when we reach the final stage
                if (
                    not self.stage_intro_hostage_dropping
                    and not self.stage_intro_hostage_landed
                ):
                    self.stage_intro_hostage_dropping = True
                    print("Starting hostage drop animation...")

        # Update hostage drop animation
        self._update_stage_intro_hostage()

        # Check if the introduction sequence is complete
        # Wait for 5 seconds after hostage lands before transitioning
        if (
            self.stage_intro_hostage_landed
            and self.stage_intro_hostage_landed_timer
            >= self.stage_intro_wait_after_landing
        ):
            self.stage_intro_active = False
            # Move to gameplay state
            self.game_state = 1
            self._reset_stage()
            self._start_stage_opening()  # Start the normal stage opening animation
            print("Stage introduction complete, starting gameplay!")

    def _update_stage_intro_hostage(self) -> None:
        """Update the hostage drop and jump animation during stage intro."""
        if (
            not self.stage_intro_hostage_dropping
            and not self.stage_intro_hostage_landed
        ):
            return

        if self.stage_intro_hostage_dropping:
            # Apply gravity to hostage
            self.stage_intro_hostage_vy += self.stage_intro_hostage_gravity
            self.stage_intro_hostage_y += self.stage_intro_hostage_vy

            # Check if hostage has landed at target position
            if self.stage_intro_hostage_y >= self.stage_intro_hostage_target_y:
                self.stage_intro_hostage_y = self.stage_intro_hostage_target_y
                self.stage_intro_hostage_vy = 0.0
                self.stage_intro_hostage_dropping = False
                self.stage_intro_hostage_landed = True
                self.stage_intro_hostage_jump_timer = 0
                self.stage_intro_hostage_landed_timer = (
                    0  # Start the 5-second wait timer
                )
                print("Hostage landed!")

        elif self.stage_intro_hostage_landed:
            # Increment the landed timer
            self.stage_intro_hostage_landed_timer += 1

            # Hostage jumping animation
            self.stage_intro_hostage_jump_timer += 1

            # Simple jumping motion (bounce up and down)
            if (
                self.stage_intro_hostage_jump_timer
                < self.stage_intro_hostage_jump_duration
            ):
                # Create a bouncing effect
                jump_phase = (
                    self.stage_intro_hostage_jump_timer % 20
                ) / 20.0  # 20 frame cycle
                if jump_phase < 0.5:
                    # Going up
                    bounce_height = jump_phase * 2.0 * 8  # 8 pixel max bounce
                else:
                    # Going down
                    bounce_height = (1.0 - jump_phase) * 2.0 * 8

                self.stage_intro_hostage_y = (
                    self.stage_intro_hostage_target_y - bounce_height
                )
            else:
                # Stop jumping, stay at target position
                self.stage_intro_hostage_y = self.stage_intro_hostage_target_y

                # Start help shake animation
                if (
                    self.stage_intro_help_shake_timer
                    < self.stage_intro_help_shake_duration
                ):
                    self.stage_intro_help_shake_timer += 1

    def _draw_stage_intro(self) -> None:
        """Draw the stage introduction sequence with side-by-side scrolling."""
        if not self.stage_intro_active or not self.stage_intro_backgrounds:
            return

        # Draw the combined background with scroll offset
        if hasattr(self, "stage_intro_combined_background"):
            scroll_offset = int(self.stage_intro_scroll_position)
            self.screen.blit(self.stage_intro_combined_background, (-scroll_offset, 0))
        else:
            # Fallback to single background
            self.screen.blit(self.stage_intro_backgrounds[0], (0, 0))

        # Add a subtle overlay to indicate this is an introduction
        overlay = pygame.Surface((128, 128))
        overlay.set_alpha(50)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Calculate which stage we're currently viewing based on scroll position
        if hasattr(self, "stage_intro_combined_background"):
            combined_width = self.stage_intro_combined_background.get_width()
            stage_width = 128

            # Calculate stage index based on scroll position
            # With reversed arrangement (6-5-4-3-2-1-0):
            # When scroll_position is at max (start), we see Stage 0 (stage 0)
            # When scroll_position is at 0 (end), we see Stage 6 (stage 5)
            # The visible area starts at scroll_position and shows 128 pixels
            visible_start_x = self.stage_intro_scroll_position
            visible_center_x = visible_start_x + (
                stage_width // 2
            )  # Center of visible area

            # Calculate which position in the combined image contains the center
            position_index = int(visible_center_x // stage_width)

            # Convert position index to stage index (reverse mapping)
            stage_count = self.stage_manager.get_stage_count()
            current_stage_index = stage_count - 1 - position_index
            current_stage_index = max(0, min(current_stage_index, stage_count - 1))
        else:
            current_stage_index = 0

        # Draw stage number text
        stage_text = f"STAGE {current_stage_index + 1}"
        text_surface = self.font.render(stage_text, False, (255, 255, 255))
        text_rect = text_surface.get_rect()
        text_x = (128 - text_rect.width) // 2
        text_y = 10
        self.screen.blit(text_surface, (text_x, text_y))

        # Draw hostage during final stage (when we've scrolled to the leftmost position - Stage 6)
        if self.stage_intro_scroll_position <= 0.0:
            # Only draw hostage if it's visible (not above screen)
            if self.stage_intro_hostage_y >= -self.hostage.get_height():
                hostage_x = int(self.stage_intro_hostage_x)
                hostage_y = int(self.stage_intro_hostage_y)
                self.screen.blit(self.hostage, (hostage_x, hostage_y))

                # Draw help image above hostage with shake effect
                if (
                    self.stage_intro_hostage_landed
                    and self.stage_intro_hostage_jump_timer
                    >= self.stage_intro_hostage_jump_duration
                    and self.stage_intro_help_shake_timer
                    < self.stage_intro_help_shake_duration
                ):

                    # Calculate shake offset
                    import random

                    shake_x = random.randint(
                        -self.stage_intro_help_shake_intensity,
                        self.stage_intro_help_shake_intensity,
                    )
                    shake_y = random.randint(
                        -self.stage_intro_help_shake_intensity,
                        self.stage_intro_help_shake_intensity,
                    )

                    # Position help image above hostage
                    help_x = (
                        hostage_x
                        + (self.hostage.get_width() - self.help.get_width()) // 2
                        + shake_x
                    )
                    help_y = hostage_y - self.help.get_height() - 5 + shake_y

                    # Ensure help image stays within screen bounds
                    help_x = max(0, min(help_x, 128 - self.help.get_width()))
                    help_y = max(0, min(help_y, 128 - self.help.get_height()))

                    self.screen.blit(self.help, (help_x, help_y))

    def _handle_darts(self) -> None:
        dart_hits = self.input_handler.get_dart_hits()
        buttons = self.input_handler.get_buttons()

        # Skip dart processing during reload sequence
        if self.reload_active:
            # Still handle buttons during reload
            if buttons.get("btn_a") and self.game_state == 1:
                self.scores = [0, 0]
            if buttons.get("btn_down"):
                self.stage_manager.next_stage()
                self._reset_stage()
                self._start_stage_opening()
                print(
                    f"Switched to stage {self.stage_manager.get_current_stage().stage_id}"
                )
            if buttons.get("btn_up"):
                self.stage_manager.previous_stage()
                self._reset_stage()
                self._start_stage_opening()
                print(
                    f"Switched to stage {self.stage_manager.get_current_stage().stage_id}"
                )
            if buttons.get("btn_b"):
                # Reset to game title screen
                self.game_state = 0
                self.text_animation_timer = 0
                self.text_visible = True
                self.enemies_can_spawn = False
                self.background_scrolling_enabled = (
                    False  # Disable background scrolling
                )
                # Reset stage index and clear stage state
                if hasattr(self.stage_manager, "current_stage_index"):
                    self.stage_manager.current_stage_index = 0
                self._reset_stage()
                # Clear any ongoing visual effects and shake
                self.hit_effect_timer = 0
                self.miss_effect_timer = 0
                self.screen_hit_effect_timer = 0
                self.screen_hit_type = "none"
                self.screen_hit_intensity = 0.0
                self.shot_type_display_timer = 0
                self.shot_type_text = ""
                self.shake_timer = 0
                self.shake_intensity = 0
                # Reset hit tracking
                self.hits_received = 0
                self.reload_active = False
                self.reload_timer = 0
                self.reload_countdown = 0
                # Stop stage introduction if active
                self.stage_intro_active = False
                # Reset hostage animation
                self.stage_intro_hostage_dropping = False
                self.stage_intro_hostage_landed = False
                self.stage_intro_hostage_jump_timer = 0
                self.stage_intro_help_shake_timer = 0
                self.stage_intro_hostage_landed_timer = 0
            return

        # Process new dart hits (event-based, only when dart first appears)
        for dart_index, x, y in dart_hits:
            # Count as a single hit event
            self.hits_received += 1
            self._check_reload_trigger()
            hit_enemy = False
            # Check each enemy for hit, but only hit the first one
            for bad in self.bad_guys.sprites():
                hit_result, body_part = bad.hit_test(x, y)
                if hit_result:
                    # Handle different body parts differently
                    if body_part == "limbs":
                        # Limb shots slow the enemy instead of killing
                        bad.apply_slow_effect()
                        # Also trigger hurt animation
                        bad.apply_hurt_animation()
                        points = 1

                        # Limb shot sound and point feedback
                        self._play_sfx(self.sfx_limb)
                        self._play_sfx(self.sfx_point)

                        # Trigger hit effect with location
                        self.hit_effect_timer = self.hit_effect_duration
                        self.hit_x = x
                        self.hit_y = y

                        # No screen effects for limb shots
                        self.screen_hit_effect_timer = 0
                        self.screen_hit_type = "none"
                        self.shot_type_display_timer = 0
                        self.shot_type_text = ""
                    else:
                        # Head and body shots
                        if isinstance(bad, Boss):
                            damage = 2 if body_part == "head" else 1
                            died = bad.apply_damage(damage)
                            # Points per damaging hit
                            points = 2 if body_part == "head" else 1
                        else:
                            bad.kill_now()
                            died = True

                        # Calculate points based on body part hit
                        if not isinstance(bad, Boss):
                            if body_part == "head":
                                points = 3
                            elif body_part == "body":
                                points = 2

                        # Play hit sounds
                        if body_part == "head":
                            self._play_sfx(self.sfx_headshot)
                        else:
                            import random as _rnd

                            if self.sfx_body_hits:
                                self._play_sfx(_rnd.choice(self.sfx_body_hits))
                        # Point feedback
                        self._play_sfx(self.sfx_point)

                        # Trigger hit effect with location
                        self.hit_effect_timer = self.hit_effect_duration
                        self.hit_x = x
                        self.hit_y = y

                        # Trigger effects for headshots (including boss even if not dead)
                        if body_part == "head":
                            # Trigger full screen hit effect for headshot
                            self.screen_hit_effect_timer = (
                                self.screen_hit_effect_duration
                            )
                            self.screen_hit_type = body_part
                            self.screen_hit_intensity = 1.0  # Maximum intensity
                            self.shake_timer = 10  # More intense shake
                            self.shake_intensity = 4

                            # Set shot type text and display timer
                            self.shot_type_display_timer = (
                                self.shot_type_display_duration
                            )
                            self.shot_type_text = "HEADSHOT!"
                        else:
                            # No effects for body shots
                            self.screen_hit_effect_timer = 0
                            self.screen_hit_type = "none"
                            self.shot_type_display_timer = 0
                            self.shot_type_text = ""

                    # Award points to the appropriate player
                    if dart_index % 2 == 0:
                        self.scores[0] += points
                    else:
                        self.scores[1] += points

                    hit_enemy = True
                    break  # Only hit one enemy per dart

            # If no enemy was hit, check hostage hit then possibly trigger miss effect
            if not hit_enemy:
                hostage_hit = False
                current_stage = self.stage_manager.get_current_stage()
                if current_stage.show_hostage:
                    hx = self.hostage_x
                    hy = self.hostage_y
                    w, h = self.hostage.get_size()
                    if hx <= x < hx + w and hy <= y < hy + h:
                        local_x = x - hx
                        local_y = y - hy
                        # Check non-transparent pixel
                        pixel = self.hostage.get_at((local_x, local_y))
                        if pixel.a > 0:
                            # Deduct 1 point from shooter
                            if dart_index % 2 == 0:
                                self.scores[0] -= 1
                            else:
                                self.scores[1] -= 1
                            hostage_hit = True

                if not hostage_hit:
                    self.miss_effect_timer = self.miss_effect_duration
                    self.miss_x = x
                    self.miss_y = y
                else:
                    # Hostage hit sound
                    self._play_sfx(self.sfx_hostage)

        if buttons.get("btn_a") and self.game_state == 1:
            self.scores = [0, 0]
        if buttons.get("btn_down"):
            self.stage_manager.next_stage()
            self._reset_stage()
            self._start_stage_opening()
            print(
                f"Switched to stage {self.stage_manager.get_current_stage().stage_id}"
            )
        if buttons["btn_up"]:
            self.stage_manager.previous_stage()
            self._reset_stage()
            self._start_stage_opening()
            print(
                f"Switched to stage {self.stage_manager.get_current_stage().stage_id}"
            )
        if buttons["btn_b"]:
            # Reset to game title screen
            self.game_state = 0
            self.text_animation_timer = 0
            self.text_visible = True
            self.enemies_can_spawn = False
            self.background_scrolling_enabled = False  # Disable background scrolling
            # Reset stage index and clear stage state
            if hasattr(self.stage_manager, "current_stage_index"):
                self.stage_manager.current_stage_index = 0
            self._reset_stage()
            # Clear any ongoing visual effects and shake
            self.hit_effect_timer = 0
            self.miss_effect_timer = 0
            self.screen_hit_effect_timer = 0
            self.screen_hit_type = "none"
            self.screen_hit_intensity = 0.0
            self.shot_type_display_timer = 0
            self.shot_type_text = ""
            self.shake_timer = 0
            self.shake_intensity = 0
            # Reset hit tracking
            self.hits_received = 0
            self.reload_active = False
            self.reload_timer = 0
            self.reload_countdown = 0
            # Stop stage introduction if active
            self.stage_intro_active = False
            # Reset hostage animation
            self.stage_intro_hostage_dropping = False
            self.stage_intro_hostage_landed = False
            self.stage_intro_hostage_jump_timer = 0
            self.stage_intro_help_shake_timer = 0
            self.stage_intro_hostage_landed_timer = 0

    def _draw_scene(self) -> None:
        # Apply screen shake offset
        shake_x = self.screen_shake_x
        shake_y = self.screen_shake_y

        # Update scrolling background if needed (only after countdown completes)
        current_stage = self.stage_manager.get_current_stage()
        if self.background_scrolling_enabled:
            current_stage.update_scrolling_background()

        # Draw current stage background
        self.screen.blit(current_stage.background, (shake_x, shake_y))

        self._blit_scores()

        # Draw enemies with screen shake
        for enemy in self.bad_guys:
            # Temporarily offset enemy position for shake
            original_centerx = enemy.rect.centerx
            original_bottom = enemy.rect.bottom
            enemy.rect.centerx = original_centerx + shake_x
            enemy.rect.bottom = original_bottom + shake_y
            self.screen.blit(enemy.image, enemy.rect)

            # Draw hit zones if debug mode is enabled
            if enemy.show_hit_zones:
                enemy.draw_hit_zones(self.screen)

            # Restore original position
            enemy.rect.centerx = original_centerx
            enemy.rect.bottom = original_bottom

        # Draw hostage after enemies so it is never covered
        if current_stage.show_hostage:
            if not self.hostage_position_set:
                self._set_hostage_position()
            self.screen.blit(
                self.hostage, (self.hostage_x + shake_x, self.hostage_y + shake_y)
            )
            # Periodically show help at the hostage position (1s every 5s)
            if self.help_timer < self.help_visible_frames:
                self.screen.blit(
                    self.help,
                    (self.hostage_x + shake_x, self.hostage_y + shake_y),
                )

        # Spawn overlays removed

        # Draw visual effects (on top of everything, no shake for effects)
        self._draw_hit_effect()
        self._draw_miss_effect()
        self._draw_screen_hit_effect()
        self._draw_shot_type_display()

        # Draw boss HP bar only on stage 5
        if current_stage.stage_id == 5:
            self._draw_boss_hp_bar()

        # Draw reload effect (on top of everything except stage opening)
        self._draw_reload_effect()

        # Draw stage opening animation (on top of everything)
        self._draw_stage_opening()

    def _tick(self) -> None:
        self.clock.tick(FPS)
        # Send framebuffer to device
        engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
        )
        # Blit directly to window
        self.window.blit(self.screen, (0, 0))
        pygame.display.flip()

    def _draw_boss_hp_bar(self) -> None:
        """Draw a simple HP bar at the top of the screen for the boss (stage 5)."""
        # Find the boss sprite if present
        boss = None
        for enemy in self.bad_guys:
            if isinstance(enemy, Boss):
                boss = enemy
                break
        if boss is None or boss.max_hp <= 0:
            # Reset animation state when boss not present
            self.boss_bar_active = False
            self.boss_bar_fill = 0.0
            return

        # Bar geometry (within 128x128 gameplay area at the top)
        bar_width = 100
        bar_height = 6
        bar_x = (128 - bar_width) // 2
        bar_y = 2

        # Background and border
        pygame.draw.rect(
            self.screen, (40, 40, 40), (bar_x, bar_y, bar_width, bar_height)
        )
        pygame.draw.rect(
            self.screen, (255, 255, 255), (bar_x, bar_y, bar_width, bar_height), 1
        )

        # Current HP fill with appear animation
        target_ratio = max(0.0, min(1.0, boss.hp / float(boss.max_hp)))
        if not self.boss_bar_active:
            # Bar just appeared - start filling from 0
            self.boss_bar_active = True
            self.boss_bar_fill = 0.0
        # Incrementally approach target on appear
        appear_speed = 0.06  # ~16 frames from 0 to full at 30 FPS
        if self.boss_bar_fill < target_ratio:
            self.boss_bar_fill = min(target_ratio, self.boss_bar_fill + appear_speed)
        elif self.boss_bar_fill > target_ratio:
            # On damage, drop immediately to the new target
            self.boss_bar_fill = target_ratio

        ratio = self.boss_bar_fill
        fill_width = int(bar_width * ratio)
        # Color from green -> yellow -> red
        if ratio > 0.5:
            color = (0, 220, 0)
        elif ratio > 0.25:
            color = (255, 200, 0)
        else:
            color = (220, 0, 0)
        if fill_width > 0:
            pygame.draw.rect(
                self.screen,
                color,
                (
                    bar_x + 1,
                    bar_y + 1,
                    fill_width - 2 if fill_width >= 2 else fill_width,
                    bar_height - 2,
                ),
            )

    def _start_celebration(self) -> None:
        self.game_state = 2
        self.celebration_active = True
        self.celebration_timer = 0
        # Determine winner
        if self.scores[0] > self.scores[1]:
            self.winner_text = "PLAYER 1 WINS"
        elif self.scores[1] > self.scores[0]:
            self.winner_text = "PLAYER 2 WINS"
        else:
            self.winner_text = "DRAW"
        # Seed a few fireworks
        self.fireworks = []
        for i in range(6):
            import random

            x = random.randint(10, 118)
            y = random.randint(10, 118)
            max_age = random.randint(20, 40)
            color_idx = random.randint(0, 2)  # 0: red, 1: yellow, 2: blue
            self.fireworks.append([x, y, 0, max_age, color_idx])

    def _update_celebration(self) -> None:
        if not self.celebration_active:
            return
        self.celebration_timer += 1
        # Update fireworks ages; respawn when finished
        for fw in self.fireworks:
            fw[2] += 1
            if fw[2] >= fw[3]:
                import random

                fw[0] = random.randint(10, 118)
                fw[1] = random.randint(10, 118)
                fw[2] = 0
                fw[3] = random.randint(20, 40)
                fw[4] = random.randint(0, 2)

        if self.celebration_timer >= self.celebration_duration:
            # Back to title
            self.game_state = 0
            self.celebration_active = False
            # Reset stage to 0 so a new game starts from the beginning
            if hasattr(self.stage_manager, "current_stage_index"):
                self.stage_manager.current_stage_index = 0
            self.text_animation_timer = 0
            self.text_visible = True

    def _draw_celebration(self) -> None:
        # Dim the background
        overlay = pygame.Surface((128, 128))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Draw fireworks as expanding circles
        for x, y, age, max_age, color_idx in self.fireworks:
            progress = age / max_age
            radius = int(3 + progress * 14)
            alpha = int(255 * (1.0 - progress))
            color = (
                (255, 0, 0)
                if color_idx == 0
                else (255, 255, 0) if color_idx == 1 else (0, 150, 255)
            )
            self._draw_circle_outline(x, y, radius, color, alpha)

        # Draw winner text
        base_text = self.font.render(self.winner_text, False, (255, 255, 255))
        base_rect = base_text.get_rect()
        scale = 1.5
        text_surface = pygame.transform.scale(
            base_text, (int(base_rect.width * scale), int(base_rect.height * scale))
        )
        text_rect = text_surface.get_rect()
        text_x = (128 - text_rect.width) // 2
        text_y = 50
        self.screen.blit(text_surface, (text_x, text_y))

    def _update_hostage_movement(self) -> None:
        """Move the hostage if movement is enabled (stage 5)."""
        if not self._hostage_move_enabled:
            return
        # Move
        self._hostage_fx += self._hostage_vx
        self._hostage_fy += self._hostage_vy
        # Gameplay area bounds for hostage sprite
        min_x, max_x = 0, 128 - self.hostage.get_width()
        min_y, max_y = 0, 128 - self.hostage.get_height()

        bounced = False
        if self._hostage_fx < min_x or self._hostage_fx > max_x:
            bounced = True
        if self._hostage_fy < min_y or self._hostage_fy > max_y:
            bounced = True

        if bounced:
            # Clamp and pick new random direction
            if self._hostage_fx < min_x:
                self._hostage_fx = float(min_x)
            if self._hostage_fx > max_x:
                self._hostage_fx = float(max_x)
            if self._hostage_fy < min_y:
                self._hostage_fy = float(min_y)
            if self._hostage_fy > max_y:
                self._hostage_fy = float(max_y)

            import random, math

            angle = random.random() * math.tau
            self._hostage_vx = math.cos(angle) * self._hostage_speed
            self._hostage_vy = math.sin(angle) * self._hostage_speed

        # Commit integer position for rendering/hit logic
        self.hostage_x = int(self._hostage_fx)
        self.hostage_y = int(self._hostage_fy)

    def run(self) -> None:
        while self.running:
            for event in pygame.event.get([pygame.QUIT]):
                if event.type == pygame.QUIT:
                    self.running = False
            if self.game_state == 0:
                self.screen.fill((0, 0, 0))
                self.screen.blit(self.title, (0, 0))
                self.animate_index = 0

                # Update text animation
                self.text_animation_timer += 1
                if (
                    self.text_animation_timer >= 30
                ):  # Blink every 30 frames (1 second at 30 FPS)
                    self.text_visible = not self.text_visible
                    self.text_animation_timer = 0

                # Draw animated "Press A to continue" text
                self._draw_press_a_text()

                # Wait for btn_a press before going into stage introduction
                buttons = engine.get_buttons()
                if buttons["btn_a"]:
                    self.game_state = 3  # Go to stage introduction first
                    self._start_stage_intro()  # Start stage introduction sequence
            elif self.game_state == 1:
                # Update hostage movement first so enemies chase latest position
                self._update_hostage_movement()
                self._handle_enemy_spawning()  # Handle dynamic enemy spawning
                self.bad_guys.update()
                self._handle_darts()
                self._check_stage_completion()  # Check if stage should progress
                self._update_effects()  # Update visual effects
                self._draw_scene()
                # Remove artificial delay - let FPS control timing
            elif self.game_state == 3:
                # Stage introduction sequence
                self._update_stage_intro()
                self._draw_stage_intro()
            elif self.game_state == 2:
                # Celebration state
                self.screen.fill((0, 0, 0))
                # Draw last stage background faintly under overlay
                current_stage = self.stage_manager.get_current_stage()
                self.screen.blit(current_stage.background, (0, 0))
                self._update_celebration()
                self._draw_celebration()
            self._tick()
        pygame.quit()
