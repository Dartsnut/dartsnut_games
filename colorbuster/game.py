import pygame
import sys
import numpy
import time
import math
import random
import os

from pydartsnut import Dartsnut

from constants import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    GameState,
    COUNTDOWN_SECONDS,
    get_font,
)
from player import Player
from stage import Stage

dartsnut = Dartsnut()


class Game:
    def __init__(self):
        pygame.init()
        pygame.font.init()
        # Initialize audio (optional)
        try:
            pygame.mixer.init()
        except Exception:
            pass
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("ColorBuster")
        self.clock = pygame.time.Clock()
        self.running = True
        self.mainDisplay = self.screen.subsurface((0, 0, 128, 128))
        self.secondaryDisplay = self.screen.subsurface((0, 128, 64, 32))

        # State management
        self.state = GameState.WAITING_FOR_START
        self.current_player = 0  # 0 for player 1, 1 for player 2
        self.stage = Stage()
        self.players = [Player(1, self.stage), Player(2, self.stage)]
        self.current_stage = 1
        self.max_stages = 9
        # End stage for this run (4 stages total by default)
        self.end_stage = self.current_stage + 3

        # Timer management
        self.countdown_seconds = COUNTDOWN_SECONDS
        self.countdown_options = [1, 2, 3, 4, 5, 10]
        # Ensure countdown_seconds is in options list
        if self.countdown_seconds not in self.countdown_options:
            self.countdown_options.append(self.countdown_seconds)
            self.countdown_options = sorted(set(self.countdown_options))
        self.countdown_index = self.countdown_options.index(self.countdown_seconds)
        self.countdown_timer = self.countdown_seconds
        self.countdown_start_time = 0
        self.stage_winner_timer = 10
        self.stage_winner_start_time = 0
        self.turn_end_animation_start_time = 0
        self.turn_end_wipe_start_time = 0
        self.turn_end_wipe_duration = 1.1
        # Delay management for turn-end board wipe
        self.turn_end_clear_at = 0
        self.turn_end_clear_started = False
        self.stage_transition_timer = 4
        self.stage_transition_start_time = 0

        # Settings (default: two players, normal difficulty)
        self.single_player_mode = False  # False = two-player
        self.difficulty = "normal"  # one of: "easy", "normal", "hard"
        self.settings_selected_index = 0  # 0 = Mode, 1 = Difficulty

        # Title screen animation state
        self.title_start_time = time.time()
        self.title_particles = []
        self._spawn_title_particles(28)

        # Game objects
        self.font = get_font(16)
        self.bad_darts = [11, 8, 10, 7, 9]
        # self.bad_darts = []
        # Miss effects overlay (for empty-space hits)
        self.miss_effects = []

        # Audio setup
        self._init_audio()
        # Start screen BGM on title
        try:
            self._play_music("start_bgm")
        except Exception:
            pass

        # Load image assets
        self._load_images()

    def _spawn_title_particles(self, count):
        for _ in range(count):
            self.title_particles.append(
                {
                    "x": random.uniform(0, 128),
                    "y": random.uniform(0, 128),
                    "vx": random.uniform(-0.15, 0.15),
                    "vy": random.uniform(0.05, 0.25),
                    "size": random.randint(1, 2),
                    "alpha": random.randint(120, 220),
                    "hue": random.randint(0, 359),
                }
            )

    def _update_title_particles(self):
        for p in self.title_particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            if p["x"] < 0:
                p["x"] += 128
            if p["x"] > 128:
                p["x"] -= 128
            if p["y"] > 128:
                p["y"] = 0
                p["x"] = random.uniform(0, 128)
                p["alpha"] = random.randint(140, 220)
                p["hue"] = random.randint(0, 359)

    def _hsv_to_rgb(self, h, s, v):
        # h: 0-359, s/v: 0-1
        h_i = int(h / 60) % 6
        f = (h / 60) - h_i
        p = int(255 * v * (1 - s))
        q = int(255 * v * (1 - f * s))
        t = int(255 * v * (1 - (1 - f) * s))
        v = int(255 * v)
        if h_i == 0:
            return v, t, p
        if h_i == 1:
            return q, v, p
        if h_i == 2:
            return p, v, t
        if h_i == 3:
            return p, q, v
        if h_i == 4:
            return t, p, v
        return v, p, q

    def _draw_title_background(self, surface):
        # Animated vertical gradient
        t = time.time() - self.title_start_time
        for y in range(128):
            phase = (y / 128.0) * math.pi * 2 + t * 0.8
            hue = (int((math.sin(phase) * 0.5 + 0.5) * 300) + 60) % 360
            r, g, b = self._hsv_to_rgb(hue, 0.6, 0.25)
            pygame.draw.line(surface, (r, g, b), (0, y), (128, y))

        # Subtle scanline glow
        for y in range(0, 128, 8):
            pygame.draw.line(surface, (255, 255, 255), (0, y), (128, y), 1)

        # Add particles
        for p in self.title_particles:
            r, g, b = self._hsv_to_rgb(p["hue"], 0.7, 0.9)
            dot = pygame.Surface((p["size"] * 2, p["size"] * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                dot, (r, g, b, p["alpha"]), (p["size"], p["size"]), p["size"]
            )
            surface.blit(dot, (int(p["x"]) - p["size"], int(p["y"]) - p["size"]))

    def _draw_simple_retro_background(self, surface, t):
        """Draw a simple retro background with animated gradient, scanlines, and a thin border."""
        width, height = surface.get_size()

        # Animated gradient
        for y in range(height):
            hue = (y / float(height) * 200 + t * 40) % 360
            r, g, b = self._hsv_to_rgb(hue, 0.35, 0.2)
            pygame.draw.line(surface, (r, g, b), (0, y), (width, y))

        # Subtle animated scanlines
        for y in range(0, height, 4):
            scan_alpha = int((math.sin(t * 4.0 + y * 0.15) * 0.25 + 0.35) * 70)
            scanline = pygame.Surface((width, 1), pygame.SRCALPHA)
            scanline.fill((255, 255, 255, scan_alpha))
            surface.blit(scanline, (0, y))

        # Thin retro border
        pygame.draw.rect(surface, (255, 255, 255), (1, 1, width - 2, height - 2), 1)

    def run(self):
        while self.running:
            self.handle_pygame_events()
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        self._shutdown()

    def handle_pygame_events(self):
        """Handle native pygame events like window close and ESC to quit."""
        for event in pygame.event.get([pygame.QUIT]):
            if event.type == pygame.QUIT:
                self.running = False
                return False
        return True

    def handle_input(self):
        dart_hits = dartsnut.get_dart_hits()
        button_events = dartsnut.get_button_events()
        self.handle_dart_hit(dart_hits)
        self.handle_keydown(button_events)

    def handle_keydown(self, event):
        # Handle B button: open settings from title, back from settings, otherwise restart
        if event.get("btn_b"):
            if self.state == GameState.WAITING_FOR_START:
                self.state = GameState.SETTINGS
                # Ensure start screen music continues in settings
                try:
                    self._play_music("start_bgm")
                except Exception:
                    pass
                return
            if self.state == GameState.SETTINGS:
                self.state = GameState.WAITING_FOR_START
                # Ensure start screen music resumes
                try:
                    self._play_music("start_bgm")
                except Exception:
                    pass
                return
            self.restart_game()
            return

        # Debug: From title, jump directly to the results screen with sample data
        if self.state == GameState.WAITING_FOR_START and event.get("btn_up"):
            self.debug_show_results(two_player=True)
            return

        # Handle A/Left/Right/Up/Down buttons by state
        if event.get("btn_a"):
            if self.state == GameState.WAITING_FOR_START:
                self.start_countdown()
            elif self.state == GameState.PLAYER_TURN:
                # Allow manual turn end: treat as if all darts were used
                current_player = self.players[self.current_player]
                current_player.hit_count = max(3, current_player.hit_count)
                # Use miss-style delay for a consistent feel
                self.end_player_turn(wipe_delay=1.0)
            elif self.state == GameState.TURN_END:
                self.start_next_player_turn()
            elif self.state == GameState.GAME_COMPLETE:
                self.restart_game()
            # In SETTINGS, A does nothing; use arrows instead

        # Arrow-style inputs for settings (up/down to select, left/right to change)
        if self.state == GameState.SETTINGS:
            if event.get("btn_up"):
                self.settings_selected_index = (self.settings_selected_index - 1) % 2
            if event.get("btn_down"):
                self.settings_selected_index = (self.settings_selected_index + 1) % 2

            if event.get("btn_left") or event.get("btn_right"):
                if self.settings_selected_index == 0:
                    # Toggle Mode 1P/2P
                    self.single_player_mode = not self.single_player_mode
                else:
                    # Adjust Difficulty
                    order = ["easy", "normal", "hard"]
                    try:
                        cur = order.index(self.difficulty)
                    except ValueError:
                        cur = 1
                    delta = -1 if event.get("btn_left") else 1
                    self.difficulty = order[(cur + delta) % len(order)]

    def debug_show_results(self, two_player: bool = True):
        """Populate sample data and jump to game-complete screen (debug entry)."""
        # Configure mode
        self.single_player_mode = not two_player
        # Reset player histories
        for p in self.players:
            p.total_stage_time = 0
            p.stage_times = []
            p.cumulative_time_at_stage_start = 0

        # Create sample per-stage times (5 rows)
        if two_player:
            # Make Player 2 the winner by giving them the lower total
            p1_samples = [32.3, 32.3, 32.3, 32.3, 32.3]
            p2_samples = [30.2, 30.2, 30.7, 30.2, 30.2]
            self.players[0].stage_times = p1_samples[:]
            self.players[1].stage_times = p2_samples[:]
            self.players[0].total_stage_time = sum(p1_samples)
            self.players[1].total_stage_time = sum(p2_samples)
        else:
            p1_samples = [30.2, 29.9, 31.1, 30.5, 29.8]
            self.players[0].stage_times = p1_samples[:]
            self.players[0].total_stage_time = sum(p1_samples)
            self.players[1].stage_times = []
            self.players[1].total_stage_time = 0

        # Enter results screen
        self.state = GameState.GAME_COMPLETE
        try:
            self._stop_music()
            self._play_sfx("victory")
        except Exception:
            pass
        print(f"State changed to: {self.state.value} (debug_show_results)")

    def handle_dart_hit(self, dart_hits):
        """Handle dart hit at position

        Args:
            dart_hits: List of tuples (dart_index, x, y) for new dart hits
        """
        if self.state == GameState.PLAYER_TURN:
            # Check if hit is within main display area
            for dart_index, x, y in dart_hits:
                dart = (x, y)
                print(f"dart: {dart}")
                hit_any = False
                for rect in self.stage.rectangles:
                    if rect.rect.collidepoint(dart):
                        self.process_rectangle_hit(rect)
                        hit_any = True
                        break
                # Empty-space miss handling
                if not hit_any:
                    self.process_empty_space_miss(dart)

    def get_rectangle_at_pos(self, pos):
        """Get rectangle at given position"""
        for rectangle in self.stage.rectangles:
            if rectangle.rect.collidepoint(pos):
                return rectangle
        return None

    def process_rectangle_hit(self, rectangle):
        """Process a rectangle hit by current player"""
        current_player = self.players[self.current_player]
        is_valid_hit = current_player.hit_rectangle(rectangle.index)

        # Play hit/miss sound and trigger wrong-hit animation
        try:
            if is_valid_hit:
                self._play_sfx("hit")
            else:
                self._play_sfx("miss")
                # Trigger wrong-hit animation on the rectangle
                if hasattr(rectangle, "trigger_wrong_hit"):
                    rectangle.trigger_wrong_hit()
        except Exception:
            pass

        # Determine if this hit ends the turn (after incrementing hit_count)
        will_end_turn = (
            current_player.hit_count >= 3 or current_player.is_stage_complete()
        )

        # Remove rectangle from stage immediately on valid hit so its animation starts now
        if is_valid_hit and rectangle in self.stage.rectangles:
            self.stage.remove_rectangle(rectangle)

        # Check if turn is over (3 hits or stage complete)
        if will_end_turn:
            print(
                f"Player {self.current_player + 1} stage complete: {current_player.is_stage_complete()}"
            )
            # Start turn end with a precise pre-wipe delay
            pre_wipe_delay = 0.5 if is_valid_hit else 1.0
            self.end_player_turn(wipe_delay=pre_wipe_delay)

    def process_empty_space_miss(self, pos):
        """Register a miss when hitting empty space and trigger animation."""
        current_player = self.players[self.current_player]
        # Increment hit count without advancing target
        current_player.hit_rectangle(-1)
        # Play miss sfx
        try:
            self._play_sfx("miss")
        except Exception:
            pass
        # Spawn miss effect at impact position
        self._spawn_miss_effect(pos)

        # End turn if out of darts
        will_end_turn = (
            current_player.hit_count >= 3 or current_player.is_stage_complete()
        )
        if will_end_turn:
            self.end_player_turn(wipe_delay=1.0)

    def _spawn_miss_effect(self, pos):
        """Create a short-lived miss effect at pos (x, y)."""
        effect = {
            "x": int(pos[0]),
            "y": int(pos[1]),
            "start": time.time(),
            "duration": 0.6,
        }
        self.miss_effects.append(effect)

    def _update_miss_effects(self):
        now = time.time()
        self.miss_effects = [
            e for e in self.miss_effects if (now - e["start"]) < e["duration"]
        ]

    def _draw_miss_effects(self, surface):
        now = time.time()
        for e in self.miss_effects:
            t = (now - e["start"]) / max(0.001, e["duration"])
            t = max(0.0, min(1.0, t))
            alpha = int((1.0 - t) * 200) + 30
            radius = int(4 + t * 10)
            x = e["x"]
            y = e["y"]
            # Draw an expanding faint ring
            ring = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(
                ring, (255, 80, 80, alpha), (radius + 1, radius + 1), radius, 2
            )
            surface.blit(ring, (x - radius - 1, y - radius - 1))
            # Draw a small fading X
            line_len = int(6 + t * 6)
            color = (255, 100, 100, alpha)
            cross = pygame.Surface(
                (line_len * 2 + 1, line_len * 2 + 1), pygame.SRCALPHA
            )
            pygame.draw.line(cross, color, (0, 0), (line_len * 2, line_len * 2), 2)
            pygame.draw.line(cross, color, (line_len * 2, 0), (0, line_len * 2), 2)
            surface.blit(cross, (x - line_len, y - line_len))

    def start_countdown(self):
        """Start countdown for current player's turn"""
        # If starting from title, set initial stage by difficulty and reset players
        if self.state == GameState.WAITING_FOR_START:
            self.current_stage = self._start_stage_for_difficulty()
            self.end_stage = self.current_stage + 3
            self.stage.setLevel(self.current_stage)
            for player in self.players:
                player.start_stage()
        self.state = GameState.COUNTDOWN
        self.countdown_timer = self.countdown_seconds
        self.countdown_start_time = time.time()
        # Audio: starting countdown — start BGM and loop countdown tick
        try:
            self._play_music("play_bgm")
            self._start_countdown_loop()
        except Exception:
            pass
        print(f"State changed to: {self.state.value}")

    def start_next_player_turn(self):
        """Start turn for next player"""
        # Single-player: never switch players; keep 3-dart cadence
        if self.single_player_mode:
            if self.players[0].is_stage_complete():
                self.complete_stage()
            else:
                # Repopulate stage with remaining rectangles for the same player
                self.stage.repopulate_for_player(self.players[0])
                self.start_countdown()
            return

        # Check if both players have completed the stage
        if self.players[0].is_stage_complete() and self.players[1].is_stage_complete():
            self.complete_stage()
        else:
            # Check if the other player has already finished the stage
            other_player = (self.current_player + 1) % 2
            if self.players[other_player].is_stage_complete():
                # Other player has finished, let current player continue
                # Repopulate stage for current player to show remaining rectangles
                self.stage.repopulate_for_player(self.players[self.current_player])
                self.start_countdown()
            else:
                # Switch to next player and repopulate stage
                self.current_player = other_player
                self.stage.repopulate_for_player(self.players[self.current_player])
                self.start_countdown()

    def end_player_turn(self, wipe_delay: float = 1.0):
        """End current player's turn.

        wipe_delay: seconds to wait before starting the wipe animation.
        """
        # Accumulate the current turn time to total stage time
        self.players[self.current_player].end_turn()
        # Add a delay before wiping the board and reset wipe flags
        self.turn_end_clear_at = time.time() + max(0.0, float(wipe_delay))
        self.turn_end_clear_started = False
        self.turn_end_wipe_start_time = 0
        self.state = GameState.TURN_END_ANIMATING
        print(f"State changed to: {self.state.value}")

    def complete_stage(self):
        """Complete current stage and immediately transition (no per-stage points)."""
        # Stop countdown tick and play a quick victory cue
        try:
            self._stop_countdown_loop()
            self._play_sfx("victory")
        except Exception:
            pass

        # Finalize timing for both players
        self.players[0].end_turn()
        self.players[1].end_turn()
        # Push per-stage time into history for both players
        try:
            self.players[0].finalize_stage()
            self.players[1].finalize_stage()
        except Exception:
            pass

        # Skip the stage-complete winner screen; go straight to next stage/transition
        self.next_stage()
        return

    def restart_game(self):
        """Restart the game"""
        self.current_stage = self._start_stage_for_difficulty()
        self.current_player = 0
        # Reset cumulative timers and points
        for p in self.players:
            p.points = 0
            p.total_stage_time = 0
            p.stage_times = []
            p.cumulative_time_at_stage_start = 0
        self.state = GameState.WAITING_FOR_START
        self.stage.setLevel(self.current_stage)
        for player in self.players:
            player.start_stage()
        # Audio: back to title (play start BGM on main screen)
        try:
            self._stop_countdown_loop()
            self._play_music("start_bgm")
        except Exception:
            pass

    def update(self):
        """Update game state based on current state"""
        # Pending turn-end scheduling is handled directly via end_player_turn(wipe_delay)

        if self.state == GameState.COUNTDOWN:
            self.update_countdown()
        elif self.state == GameState.PLAYER_TURN:
            self.stage.update()
            self._update_miss_effects()
        elif self.state == GameState.TURN_END_ANIMATING:
            self.update_turn_end_animation()
        elif self.state == GameState.STAGE_COMPLETE:
            self.update_stage_complete()
        elif self.state == GameState.STAGE_TRANSITION:
            self.update_stage_transition()
        elif self.state == GameState.WAITING_FOR_START:
            self._update_title_particles()

    def update_countdown(self):
        """Update countdown timer"""
        elapsed = time.time() - self.countdown_start_time
        self.countdown_timer = max(0, self.countdown_seconds - int(elapsed))

        if self.countdown_timer <= 0:
            self.start_player_turn()

    def update_turn_end_animation(self):
        """Update turn end animation timer"""
        self.stage.update()
        # Start the clear after the delay has elapsed (only once)
        if (
            (not self.turn_end_clear_started)
            and self.turn_end_clear_at > 0
            and time.time() >= self.turn_end_clear_at
        ):
            self.stage.clear_stage()
            self.turn_end_clear_started = True
            self.turn_end_wipe_start_time = time.time()
            # Play turn-end SFX exactly when the wipe begins
            try:
                self._play_sfx("turnend")
            except Exception:
                pass
        # Consider animation complete once our overlay wipe finishes
        if self.turn_end_clear_started and self.turn_end_wipe_start_time > 0:
            if (
                time.time() - self.turn_end_wipe_start_time
            ) >= self.turn_end_wipe_duration:
                self.state = GameState.TURN_END
                # Start timer for simple retro background animation on turn-end screen
                self.turn_end_animation_start_time = time.time()
                print(f"State changed to: {self.state.value}")

    def start_player_turn(self):
        """Start active gameplay for current player"""
        self.state = GameState.PLAYER_TURN
        self.players[self.current_player].start_turn()
        # Audio: gameplay — stop countdown tick, keep BGM playing
        try:
            self._stop_countdown_loop()
        except Exception:
            pass
        print(
            f"State changed to: {self.state.value} for Player {self.current_player + 1}"
        )

    def update_stage_complete(self):
        """Update stage complete timer"""
        elapsed = time.time() - self.stage_winner_start_time

        if elapsed >= 10:
            self.next_stage()

    def update_stage_transition(self):
        """Update stage transition timer"""
        elapsed = time.time() - self.stage_transition_start_time

        if elapsed >= 4:
            # Transition to next stage setup and go directly to countdown
            self.current_player = 0
            self.stage.setLevel(self.current_stage)
            for player in self.players:
                player.start_stage()
            self.start_countdown()
            print(
                f"State changed to: {self.state.value} for Stage {self.current_stage}"
            )

    def next_stage(self):
        """Move to next stage or complete game"""
        self.current_stage += 1

        if self.current_stage > getattr(self, "end_stage", self.max_stages):
            # Compute winner by total cumulative time
            p1_total = self.players[0].get_stage_time()
            p2_total = self.players[1].get_stage_time()

            if not self.single_player_mode:
                if p1_total < p2_total:
                    self.final_winner = 0
                elif p2_total < p1_total:
                    self.final_winner = 1
                else:
                    self.final_winner = -1  # tie
            else:
                self.final_winner = 0

            self.state = GameState.GAME_COMPLETE
            # Audio: game complete — stop BGM on main screen only
            try:
                self._stop_music()
                self._play_sfx("victory")
            except Exception:
                pass
            print(f"State changed to: {self.state.value}")
        else:
            # Start stage transition instead of going directly to waiting screen
            self.state = GameState.STAGE_TRANSITION
            self.stage_transition_timer = 4
            self.stage_transition_start_time = time.time()
            print(
                f"State changed to: {self.state.value} for Stage {self.current_stage}"
            )

    def _start_stage_for_difficulty(self) -> int:
        if self.difficulty == "easy":
            return 1
        if self.difficulty == "hard":
            return 5
        return 3  # normal

    def draw(self):
        """Draw game based on current state"""
        # Clear displays
        self.mainDisplay.fill((0, 0, 0))
        self.secondaryDisplay.fill((0, 0, 0))

        if self.state == GameState.WAITING_FOR_START:
            self.draw_waiting_screen()
        elif self.state == GameState.SETTINGS:
            self.draw_settings_screen()
        elif self.state == GameState.COUNTDOWN:
            self.draw_countdown_screen()
        elif self.state == GameState.PLAYER_TURN:
            self.draw_game_screen()
        elif self.state == GameState.TURN_END_ANIMATING:
            self.draw_turn_end_animation_screen()
        elif self.state == GameState.TURN_END:
            self.draw_turn_end_screen()
        elif self.state == GameState.STAGE_COMPLETE:
            self.draw_stage_complete_screen()
        elif self.state == GameState.STAGE_TRANSITION:
            self.draw_stage_transition_screen()
        elif self.state == GameState.GAME_COMPLETE:
            self.draw_game_complete_screen()

        # Always draw scoreboard
        self.draw_scoreboard()

        # Update frame buffer
        dartsnut.update_frame_buffer(
            numpy.transpose(pygame.surfarray.pixels3d(self.screen), axes=(1, 0, 2))
        )
        # pygame.display.flip()

    def _draw_dart_icon(self, surface, x, y, color):
        """Draw a small dart icon at (x, y) top-left.

        Icon dimensions ~6x10 pixels, oriented upward.
        """
        # Tip (top)
        tip_points = [(x + 3, y), (x + 1, y + 3), (x + 5, y + 3)]
        pygame.draw.polygon(surface, color, tip_points)

        # Shaft (vertical)
        pygame.draw.rect(surface, color, pygame.Rect(x + 2, y + 3, 2, 5))

        # Tail (flight) at bottom
        flight_points = [(x + 3, y + 9), (x + 1, y + 7), (x + 5, y + 7)]
        pygame.draw.polygon(surface, color, flight_points)

    def draw_waiting_screen(self):
        """Draw waiting for start screen"""
        # Simple retro animated background (same style as turn-end)
        t = time.time() - self.title_start_time
        self._draw_simple_retro_background(self.mainDisplay, t)

        # Bouncing title with shadow
        bounce = math.sin(t * 2.0) * 3

        title_font = get_font(32)
        title_text = "ColorBuster"
        shadow = title_font.render(title_text, False, (0, 0, 0))
        title = title_font.render(title_text, False, (255, 255, 255))

        center_x = 64
        center_y = 42 + int(bounce)
        shadow_rect = shadow.get_rect(center=(center_x + 1, center_y + 1))
        title_rect = title.get_rect(center=(center_x, center_y))
        self.mainDisplay.blit(shadow, shadow_rect)
        self.mainDisplay.blit(title, title_rect)

        # Pulsing "Press A" prompt
        prompt_font = get_font(20)
        prompt_text = prompt_font.render("Press A to Start", False, (255, 255, 255))
        alpha = int((math.sin(t * 4.0) * 0.5 + 0.5) * 200) + 55
        prompt_text.set_alpha(alpha)
        prompt_rect = prompt_text.get_rect(center=(64, 88))
        self.mainDisplay.blit(prompt_text, prompt_rect)

        # Draw a small A button icon
        btn = pygame.Surface((14, 14), pygame.SRCALPHA)
        pygame.draw.circle(btn, (255, 255, 255, alpha), (7, 7), 7)
        pygame.draw.circle(btn, (0, 0, 0, alpha), (7, 7), 6, 2)
        a_font = get_font(16)
        a = a_font.render("A", False, (0, 0, 0))
        a_rect = a.get_rect(center=(7, 7))
        btn.blit(a, a_rect)
        self.mainDisplay.blit(btn, (64 - 7, 102 - 7))

        # Subtle hint for settings
        settings_font = get_font(16)
        settings_text = settings_font.render(
            "Press B: Settings", False, (220, 220, 220)
        )
        settings_rect = settings_text.get_rect(center=(64, 118))
        self.mainDisplay.blit(settings_text, settings_rect)

    def draw_settings_screen(self):
        """Draw settings screen"""
        # Use retro animated background
        t = time.time() - self.title_start_time
        self._draw_simple_retro_background(self.mainDisplay, t)

        # Title
        title_font = get_font(24)
        title_surface = title_font.render("Settings", False, (255, 255, 255))
        title_rect = title_surface.get_rect(center=(64, 24))
        self.mainDisplay.blit(title_surface, title_rect)

        # Options: Single Player toggle and Difficulty cycle
        option_font = get_font(18)
        sp_mode_text = "Mode: 1P" if self.single_player_mode else "Mode: 2P"
        # Indicate selection with brackets
        sp_label = sp_mode_text
        if self.settings_selected_index == 0:
            sp_label = f"> {sp_label} <"
        sp_surface = option_font.render(sp_label, False, (230, 230, 230))
        sp_rect = sp_surface.get_rect(center=(64, 58))
        self.mainDisplay.blit(sp_surface, sp_rect)

        diff_label = f"Difficulty: {self.difficulty.title()}"
        if self.settings_selected_index == 1:
            diff_label = f"> {diff_label} <"
        diff_surface = option_font.render(diff_label, False, (230, 230, 230))
        diff_rect = diff_surface.get_rect(center=(64, 84))
        self.mainDisplay.blit(diff_surface, diff_rect)

    def draw_countdown_screen(self):
        """Draw countdown screen"""
        self.stage.draw(self.mainDisplay)

        t = time.time() - self.countdown_start_time

        # Dynamic background with color cycling
        for y in range(128):
            hue = (y / 128.0 * 360 + t * 50) % 360
            r, g, b = self._hsv_to_rgb(hue, 0.3, 0.15)
            pygame.draw.line(self.mainDisplay, (r, g, b), (0, y), (128, y))

        # Animated overlay with pulsing effect
        overlay_alpha = int((math.sin(t * 10.0) * 0.3 + 0.7) * 80)
        overlay = pygame.Surface((128, 128), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, overlay_alpha))
        self.mainDisplay.blit(overlay, (0, 0))

        # Particle explosion effect for each countdown number
        if self.countdown_timer == 3:
            self._draw_particle_explosion(64, 64, (255, 100, 100), t)
        elif self.countdown_timer == 2:
            self._draw_particle_explosion(64, 64, (255, 200, 100), t)
        else:
            self._draw_particle_explosion(64, 64, (100, 255, 100), t)

        # Main countdown display
        center = (64, 64)

        # Outer ring with rotation
        ring_radius = 35
        ring_angle = t * 3.0
        for i in range(12):
            angle = (i / 12.0) * 2 * math.pi + ring_angle
            x = center[0] + math.cos(angle) * ring_radius
            y = center[1] + math.sin(angle) * ring_radius
            alpha = int((math.sin(angle * 4 + t * 6.0) * 0.5 + 0.5) * 255)
            pygame.draw.circle(
                self.mainDisplay, (255, 255, 255, alpha), (int(x), int(y)), 2
            )

        # Inner pulsing circle
        pulse = math.sin(t * 8.0) * 0.3 + 1.0
        inner_radius = int(25 * pulse)
        pygame.draw.circle(self.mainDisplay, (40, 40, 40), center, inner_radius + 3)
        pygame.draw.circle(self.mainDisplay, (20, 20, 20), center, inner_radius)

        # Progress arc with rainbow effect (respect configured countdown length)
        progress = 1.0 - (self.countdown_timer / float(self.countdown_seconds))
        if progress > 0:
            start_angle = -90
            end_angle = start_angle + (progress * 360)

            arc_surface = pygame.Surface(
                (inner_radius * 2 + 6, inner_radius * 2 + 6), pygame.SRCALPHA
            )
            arc_center = (inner_radius + 3, inner_radius + 3)

            # Rainbow gradient arc
            segments = 20
            for i in range(segments):
                seg_start = start_angle + (i / segments) * (end_angle - start_angle)
                seg_end = start_angle + ((i + 1) / segments) * (end_angle - start_angle)
                if seg_end > end_angle:
                    seg_end = end_angle

                hue = (i / segments * 360 + t * 100) % 360
                r, g, b = self._hsv_to_rgb(hue, 0.8, 0.9)

                pygame.draw.arc(
                    arc_surface,
                    (r, g, b, 255),
                    (0, 0, inner_radius * 2 + 6, inner_radius * 2 + 6),
                    math.radians(seg_start),
                    math.radians(seg_end),
                    4,
                )

            self.mainDisplay.blit(
                arc_surface,
                (center[0] - inner_radius - 3, center[1] - inner_radius - 3),
            )

        # Super cool countdown number
        number_pulse = math.sin(t * 12.0) * 0.4 + 1.0
        font_size = int(56 * number_pulse)
        countdown_font = get_font(font_size)

        # Glowing effect
        glow_layers = 5
        for i in range(glow_layers):
            glow_alpha = int((1.0 - i / glow_layers) * 100)
            glow_color = (
                (255, 255, 255)
                if self.countdown_timer == 3
                else (255, 200, 100) if self.countdown_timer == 2 else (100, 255, 100)
            )

            glow = countdown_font.render(
                str(self.countdown_timer), False, (*glow_color, glow_alpha)
            )
            glow_rect = glow.get_rect(center=(center[0] + i * 2, center[1] + i * 2))
            self.mainDisplay.blit(glow, glow_rect)

        # Main number with shadow
        shadow = countdown_font.render(str(self.countdown_timer), False, (0, 0, 0))
        shadow_rect = shadow.get_rect(center=(center[0] + 3, center[1] + 3))
        self.mainDisplay.blit(shadow, shadow_rect)

        # Main number
        if self.countdown_timer == 3:
            color = (255, 100, 100)
        elif self.countdown_timer == 2:
            color = (255, 200, 100)
        else:
            color = (100, 255, 100)

        number = countdown_font.render(str(self.countdown_timer), False, color)
        number_rect = number.get_rect(center=center)
        self.mainDisplay.blit(number, number_rect)

        # Player indicator with advanced styling
        player_color = (255, 100, 100) if self.current_player == 0 else (100, 100, 255)

        # Animated player badge
        badge_pulse = math.sin(t * 5.0) * 0.2 + 1.0
        badge_width = int(80 * badge_pulse)
        badge_height = 20
        badge_x = 64 - badge_width // 2
        badge_y = 15

        # Glowing badge background
        glow_alpha = int((math.sin(t * 4.0) * 0.4 + 0.6) * 120)
        glow_surface = pygame.Surface(
            (badge_width + 8, badge_height + 8), pygame.SRCALPHA
        )
        pygame.draw.rect(
            glow_surface,
            (*player_color, glow_alpha),
            (0, 0, badge_width + 8, badge_height + 8),
            border_radius=12,
        )
        self.mainDisplay.blit(glow_surface, (badge_x - 4, badge_y - 4))

        # Main badge
        badge_surface = pygame.Surface((badge_width, badge_height), pygame.SRCALPHA)
        pygame.draw.rect(
            badge_surface,
            player_color,
            (0, 0, badge_width, badge_height),
            border_radius=10,
        )
        pygame.draw.rect(
            badge_surface,
            (255, 255, 255, 150),
            (0, 0, badge_width, badge_height),
            width=2,
            border_radius=10,
        )
        self.mainDisplay.blit(badge_surface, (badge_x, badge_y))

        # Player text with glow
        player_font = get_font(16)
        player_text = f"P{self.current_player + 1}"

        # Text glow
        for i in range(3):
            glow_alpha = int((1.0 - i / 3) * 80)
            text_glow = player_font.render(
                player_text, False, (*player_color, glow_alpha)
            )
            text_glow_rect = text_glow.get_rect(center=(64 + i, 25 + i))
            self.mainDisplay.blit(text_glow, text_glow_rect)

        text_surface = player_font.render(player_text, False, (255, 255, 255))
        text_rect = text_surface.get_rect(center=(64, 25))
        self.mainDisplay.blit(text_surface, text_rect)

        # Floating particles around the screen
        for i in range(15):
            angle = (i / 15.0) * 2 * math.pi + t * 2.0
            radius = 45 + math.sin(t * 3.0 + i) * 10
            x = center[0] + math.cos(angle) * radius
            y = center[1] + math.sin(angle) * radius
            particle_alpha = int((math.sin(angle * 2 + t * 5.0) * 0.5 + 0.5) * 200)
            particle_size = int((math.sin(t * 4.0 + i) * 0.5 + 0.5) * 3) + 1

            particle = pygame.Surface(
                (particle_size * 2, particle_size * 2), pygame.SRCALPHA
            )
            pygame.draw.circle(
                particle,
                (255, 255, 255, particle_alpha),
                (particle_size, particle_size),
                particle_size,
            )
            self.mainDisplay.blit(
                particle, (int(x) - particle_size, int(y) - particle_size)
            )

    def _draw_particle_explosion(self, x, y, color, t):
        """Draw particle explosion effect"""
        particles = 8
        for i in range(particles):
            angle = (i / particles) * 2 * math.pi + t * 2.0
            distance = 20 + math.sin(t * 8.0 + i) * 10
            px = x + math.cos(angle) * distance
            py = y + math.sin(angle) * distance
            alpha = int((math.sin(t * 6.0 + i) * 0.5 + 0.5) * 255)
            size = int((math.sin(t * 4.0 + i) * 0.5 + 0.5) * 4) + 1

            particle = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(particle, (*color, alpha), (size, size), size)
            self.mainDisplay.blit(particle, (int(px) - size, int(py) - size))

    def draw_game_screen(self):
        """Draw active gameplay screen"""
        current_player = self.players[self.current_player]
        # Draw stage so active and disappearing rectangles render
        self.stage.draw(self.mainDisplay)
        # Draw miss effects overlay
        self._draw_miss_effects(self.mainDisplay)

    def draw_turn_end_animation_screen(self):
        """Draw turn end animation screen"""
        # Draw underlying stage (allows last-hit animation to play during pre-wipe delay)
        self.stage.draw(self.mainDisplay)
        # Draw stylish overlay wipe to cover the whole stage
        if self.turn_end_wipe_start_time > 0:
            t = (time.time() - self.turn_end_wipe_start_time) / max(
                0.001, self.turn_end_wipe_duration
            )
            t = max(0.0, min(1.0, t))
            self._draw_turn_end_wipe(self.mainDisplay, t)

    def _draw_turn_end_wipe(self, surface, progress):
        """Draw a slick staged stripe wipe covering the playfield.

        Progress 0..1. Uses staggered vertical stripes that fall to cover the screen.
        """
        width, height = surface.get_size()
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)

        stripes = 8
        stripe_width = int(math.ceil(width / stripes))
        stagger = 0.6  # portion of duration used to stagger starts across stripes

        # Accent color follows current player color
        accent = (255, 100, 100) if self.current_player == 0 else (100, 100, 255)

        for i in range(stripes):
            start_offset = (i / max(1, stripes - 1)) * stagger
            local = (progress - start_offset) / max(0.001, 1.0 - stagger)
            local = max(0.0, min(1.0, local))
            eased = 1.0 - pow(1.0 - local, 3)  # ease-out cubic
            cover_h = int(height * eased)

            x = i * stripe_width
            rect = pygame.Rect(x, 0, stripe_width, cover_h)
            overlay.fill((0, 0, 0, 220), rect)

            # Accent line at the advancing edge for a slick look
            if 0 < cover_h < height:
                pygame.draw.line(
                    overlay,
                    (*accent, 255),
                    (x, cover_h),
                    (min(width - 1, x + stripe_width - 1), cover_h),
                    1,
                )

        surface.blit(overlay, (0, 0))

    # ----------------------
    # Audio helpers
    # ----------------------
    def _init_audio(self):
        base_dir = os.path.dirname(__file__)
        self.sound_dir = os.path.join(base_dir, "sound")
        self.sounds = {}
        # Preload SFX if present
        for name in ["countdown", "hit", "miss", "turnend", "victory"]:
            path = os.path.join(self.sound_dir, f"{name}.mp3")
            if os.path.exists(path):
                try:
                    self.sounds[name] = pygame.mixer.Sound(path)
                except Exception:
                    pass

        # Music files
        self.music_files = {}
        for name in ["start_bgm", "play_bgm"]:
            path = os.path.join(self.sound_dir, f"{name}.mp3")
            if os.path.exists(path):
                self.music_files[name] = path
        self.current_music = None

        # Reserve a channel for countdown loop
        try:
            pygame.mixer.set_num_channels(8)
            self.countdown_channel = pygame.mixer.Channel(7)
        except Exception:
            self.countdown_channel = None

    def _play_sfx(self, name: str):
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass

    def _play_music(self, name: str):
        path = self.music_files.get(name)
        if path is None:
            return
        if self.current_music == name:
            return
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(-1)
            self.current_music = name
        except Exception:
            self.current_music = None

    def _stop_music(self):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        self.current_music = None

    def _start_countdown_loop(self):
        snd = self.sounds.get("countdown")
        if snd is None:
            return
        try:
            if self.countdown_channel is not None:
                self.countdown_channel.play(snd, loops=-1)
        except Exception:
            pass

    def _stop_countdown_loop(self):
        try:
            if self.countdown_channel is not None:
                self.countdown_channel.stop()
        except Exception:
            pass

    def _load_images(self):
        """Load clock and dart images from assets directory"""
        base_dir = os.path.dirname(__file__)
        assets_dir = os.path.join(base_dir, "assets")

        # Load clock images
        self.clock_images = []
        for i in [1, 2]:
            path = os.path.join(assets_dir, f"clock_{i}.png")
            if os.path.exists(path):
                try:
                    self.clock_images.append(pygame.image.load(path).convert_alpha())
                except Exception:
                    self.clock_images.append(None)
            else:
                self.clock_images.append(None)

        # Load dart images
        self.dart_images = {}
        for color in ["red", "blue", "yellow", "green"]:
            path = os.path.join(assets_dir, f"{color}_dart.png")
            if os.path.exists(path):
                try:
                    self.dart_images[color] = pygame.image.load(path).convert_alpha()
                except Exception:
                    self.dart_images[color] = None
            else:
                self.dart_images[color] = None

    def _shutdown(self):
        """Gracefully stop audio and quit pygame when the game loop ends."""
        try:
            self._stop_countdown_loop()
            self._stop_music()
        except Exception:
            pass
        try:
            pygame.quit()
        except Exception:
            pass
        try:
            sys.exit(0)
        except Exception:
            pass

    def draw_turn_end_screen(self):
        """Draw turn end screen"""
        # Simple retro animated background (gradient + scanlines + border)
        t = time.time() - self.turn_end_animation_start_time
        self._draw_simple_retro_background(self.mainDisplay, t)

        # Line 1: current player completed
        title_font = get_font(22)
        if self.single_player_mode:
            title_text = "TURN COMPLETE"
        else:
            title_text = f"P{self.current_player + 1} COMPLETE"
        title_surface = title_font.render(title_text, False, (255, 255, 255))
        title_rect = title_surface.get_rect(center=(64, 58))
        self.mainDisplay.blit(title_surface, title_rect)

        # Line 2: prompt for next player
        prompt_font = get_font(18)
        prompt_text = (
            "Press A: Continue" if self.single_player_mode else "Press A: Next"
        )
        prompt_surface = prompt_font.render(prompt_text, False, (230, 230, 230))
        prompt_rect = prompt_surface.get_rect(center=(64, 86))
        self.mainDisplay.blit(prompt_surface, prompt_rect)

    def _draw_celebration_particles(self, x, y, color, t):
        """Draw celebration particle effect"""
        particles = 12
        for i in range(particles):
            angle = (i / particles) * 2 * math.pi + t * 3.0
            distance = 25 + math.sin(t * 6.0 + i) * 15
            px = x + math.cos(angle) * distance
            py = y + math.sin(angle) * distance
            alpha = int((math.sin(t * 8.0 + i) * 0.5 + 0.5) * 255)
            size = int((math.sin(t * 5.0 + i) * 0.5 + 0.5) * 5) + 2

            particle = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(particle, (*color, alpha), (size, size), size)
            self.mainDisplay.blit(particle, (int(px) - size, int(py) - size))

    def draw_stage_complete_screen(self):
        """Draw stage complete screen"""
        self.stage.draw(self.mainDisplay)

        t = time.time() - self.stage_winner_start_time

        # Single-player stage complete: show total time consumption
        if self.single_player_mode:
            # Use a celebratory background tinted for Player 1
            winner_color = (255, 100, 100)
            self._draw_victory_background(t, winner_color)

            # Main text
            center = (64, 64)
            title_pulse = math.sin(t * 10.0) * 0.4 + 1.0
            title_font = get_font(int(30 * title_pulse))
            title_text = f"Stage {self.current_stage} Complete!"

            # Title shadow and text
            shadow = title_font.render(title_text, False, (0, 0, 0))
            shadow_rect = shadow.get_rect(center=(center[0] + 2, center[1] - 6 + 2))
            self.mainDisplay.blit(shadow, shadow_rect)
            title_surface = title_font.render(title_text, False, (255, 255, 255))
            title_rect = title_surface.get_rect(center=(center[0], center[1] - 6))
            self.mainDisplay.blit(title_surface, title_rect)

            # Total time consumption
            total_time = self.players[0].get_stage_time()
            time_font = get_font(20)
            time_text = f"Total Time: {total_time:.1f}s"
            time_surface = time_font.render(time_text, False, (255, 255, 255))
            time_rect = time_surface.get_rect(center=(center[0], center[1] + 16))
            self.mainDisplay.blit(time_surface, time_rect)

            # Subtle celebratory particles
            self._draw_victory_particles(center, winner_color, t)
            return

        # Two-player flow: determine stage winner and render celebration
        player1_time = self.players[0].get_stage_time()
        player2_time = self.players[1].get_stage_time()

        if player1_time < player2_time:
            winner_player = 0
            winner_text = "PLAYER 1"
            winner_color = (255, 100, 100)
        else:
            winner_player = 1
            winner_text = "PLAYER 2"
            winner_color = (100, 100, 255)

        # Epic victory background with winner's theme
        self._draw_victory_background(t, winner_color)

        # Fireworks display with winner's colors
        self._draw_fireworks(t, winner_color)

        # Main victory display
        center = (64, 64)

        # Massive victory crown/star effect
        self._draw_victory_crown(center, winner_color, t)

        # Super epic winner-focused text
        victory_pulse = math.sin(t * 12.0) * 0.5 + 1.0
        victory_font = get_font(int(32 * victory_pulse))
        victory_text = f"{winner_text} WINS!"

        # Text glow effect with winner's color theme
        for i in range(8):
            glow_alpha = int((1.0 - i / 8) * 150)
            glow = victory_font.render(victory_text, False, (*winner_color, glow_alpha))
            glow_rect = glow.get_rect(center=(64 + i * 3, 64 + i * 3))
            self.mainDisplay.blit(glow, glow_rect)

        # Main text with shadow
        shadow = victory_font.render(victory_text, False, (0, 0, 0))
        shadow_rect = shadow.get_rect(center=(67, 67))
        self.mainDisplay.blit(shadow, shadow_rect)

        victory_surface = victory_font.render(victory_text, False, (255, 255, 255))
        victory_rect = victory_surface.get_rect(center=(64, 64))
        self.mainDisplay.blit(victory_surface, victory_rect)

        # Player-specific celebration
        self._draw_player_celebration(winner_player, winner_color, t)

        # Floating victory particles
        self._draw_victory_particles(center, winner_color, t)

        # Animated trophy/cup
        self._draw_victory_trophy(center, winner_color, t)

        # Stage completion indicator
        stage_pulse = math.sin(t * 6.0) * 0.2 + 1.0
        stage_font = get_font(int(16 * stage_pulse))
        stage_text = f"Stage {self.current_stage} Complete!"
        stage_surface = stage_font.render(stage_text, False, (255, 255, 255))
        stage_rect = stage_surface.get_rect(center=(64, 120))
        self.mainDisplay.blit(stage_surface, stage_rect)

    def draw_stage_transition_screen(self):
        """Draw retro arcade stage transition screen"""
        t = time.time() - self.stage_transition_start_time

        # Retro arcade background
        self._draw_retro_background(t)

        # Classic arcade stage display
        self._draw_arcade_stage_display(t)

        # Retro scanlines and effects
        self._draw_retro_effects(t)

        # Arcade-style countdown
        self._draw_arcade_countdown(t)

    def _draw_retro_background(self, t):
        """Draw retro arcade background"""
        # Classic arcade gradient background
        stage_colors = [
            (255, 0, 0),  # Stage 1: Red
            (0, 255, 0),  # Stage 2: Green
            (0, 0, 255),  # Stage 3: Blue
            (255, 255, 0),  # Stage 4: Yellow
            (255, 0, 255),  # Stage 5: Magenta
            (0, 255, 255),  # Stage 6: Cyan
            (255, 128, 0),  # Stage 7: Orange
            (128, 0, 255),  # Stage 8: Purple
            (255, 215, 0),  # Stage 9: Gold
        ]

        stage_color = stage_colors[(self.current_stage - 1) % len(stage_colors)]

        # Retro gradient from top to bottom
        for y in range(128):
            # Create retro gradient effect
            intensity = int(20 + (y / 128.0) * 100)
            r = min(255, stage_color[0] + intensity)
            g = min(255, stage_color[1] + intensity)
            b = min(255, stage_color[2] + intensity)

            # Add some retro flicker
            flicker = int(math.sin(t * 8.0 + y * 0.1) * 10)
            r = max(0, min(255, r + flicker))
            g = max(0, min(255, g + flicker))
            b = max(0, min(255, b + flicker))

            pygame.draw.line(self.mainDisplay, (r, g, b), (0, y), (128, y))

        # Retro border frame
        border_color = (255, 255, 255)
        pygame.draw.rect(self.mainDisplay, border_color, (0, 0, 128, 128), 3)

        # Inner border
        pygame.draw.rect(self.mainDisplay, border_color, (3, 3, 122, 122), 1)

    def _draw_arcade_stage_display(self, t):
        """Draw classic arcade stage display"""
        center = (64, 64)

        # Retro stage number with pixel-perfect styling
        stage_pulse = math.sin(t * 4.0) * 0.2 + 1.0
        stage_font = get_font(int(32 * stage_pulse))
        stage_text = f"STAGE {self.current_stage}"

        # Classic arcade text shadow (offset by 2 pixels)
        shadow = stage_font.render(stage_text, False, (0, 0, 0))
        shadow_rect = shadow.get_rect(center=(center[0] + 2, center[1] + 2))
        self.mainDisplay.blit(shadow, shadow_rect)

        # Main text
        text_surface = stage_font.render(stage_text, False, (255, 255, 255))
        text_rect = text_surface.get_rect(center=center)
        self.mainDisplay.blit(text_surface, text_rect)

        # Retro "GET READY" text below
        ready_font = get_font(24)
        ready_text = "GET READY!"

        # Blinking effect
        if int(t * 2) % 2 == 0:
            ready_surface = ready_font.render(ready_text, False, (255, 255, 0))
            ready_rect = ready_surface.get_rect(center=(64, 100))
            self.mainDisplay.blit(ready_surface, ready_rect)

    def _draw_retro_effects(self, t):
        """Draw retro arcade effects"""
        # Classic scanlines
        for y in range(0, 128, 4):
            scanline_alpha = int((math.sin(t * 3.0 + y * 0.1) * 0.3 + 0.7) * 40)
            scanline = pygame.Surface((128, 1), pygame.SRCALPHA)
            scanline.fill((255, 255, 255, scanline_alpha))
            self.mainDisplay.blit(scanline, (0, y))

        # Retro corner decorations
        corner_size = 8
        corner_color = (255, 255, 255)

        # Top-left corner
        pygame.draw.line(
            self.mainDisplay, corner_color, (10, 10), (10 + corner_size, 10), 2
        )
        pygame.draw.line(
            self.mainDisplay, corner_color, (10, 10), (10, 10 + corner_size), 2
        )

        # Top-right corner
        pygame.draw.line(
            self.mainDisplay, corner_color, (118 - corner_size, 10), (118, 10), 2
        )
        pygame.draw.line(
            self.mainDisplay, corner_color, (118, 10), (118, 10 + corner_size), 2
        )

        # Bottom-left corner
        pygame.draw.line(
            self.mainDisplay, corner_color, (10, 118 - corner_size), (10, 118), 2
        )
        pygame.draw.line(
            self.mainDisplay, corner_color, (10, 118), (10 + corner_size, 118), 2
        )

        # Bottom-right corner
        pygame.draw.line(
            self.mainDisplay, corner_color, (118 - corner_size, 118), (118, 118), 2
        )
        pygame.draw.line(
            self.mainDisplay, corner_color, (118, 118 - corner_size), (118, 118), 2
        )

    def _draw_arcade_countdown(self, t):
        """Draw arcade-style countdown"""
        remaining = max(0, 4 - int(t))

        if remaining > 0:
            # Retro countdown font
            countdown_font = get_font(48)
            countdown_text = str(remaining)

            # Classic arcade countdown styling
            center = (64, 120)

            # Background circle
            pygame.draw.circle(self.mainDisplay, (0, 0, 0), center, 20)
            pygame.draw.circle(self.mainDisplay, (255, 255, 255), center, 20, 2)

            # Countdown number
            countdown_surface = countdown_font.render(
                countdown_text, False, (255, 255, 255)
            )
            countdown_rect = countdown_surface.get_rect(center=center)
            self.mainDisplay.blit(countdown_surface, countdown_rect)

    def _draw_victory_background(self, t, winner_color):
        """Draw epic victory background with winner's theme"""
        # Animated gradient background with winner's color influence
        for y in range(128):
            base_hue = 0
            if winner_color == (255, 100, 100):  # Player 1 (red)
                base_hue = 0
            else:  # Player 2 (blue)
                base_hue = 240

            hue = (base_hue + y / 128.0 * 60 + t * 20) % 360
            r, g, b = self._hsv_to_rgb(hue, 0.6, 0.3)
            pygame.draw.line(self.mainDisplay, (r, g, b), (0, y), (128, y))

        # Animated overlay
        overlay_alpha = int((math.sin(t * 4.0) * 0.3 + 0.7) * 120)
        overlay = pygame.Surface((128, 128), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, overlay_alpha))
        self.mainDisplay.blit(overlay, (0, 0))

    def _draw_fireworks(self, t, winner_color):
        """Draw fireworks effect with winner's colors"""
        # Multiple firework bursts
        firework_positions = [(32, 32), (96, 32), (64, 96), (20, 80), (108, 80)]

        for i, pos in enumerate(firework_positions):
            burst_time = t + i * 0.5
            if int(burst_time * 2) % 3 == 0:  # Burst every 1.5 seconds
                self._draw_firework_burst(pos[0], pos[1], burst_time, winner_color)

    def _draw_player_celebration(self, winner_player, winner_color, t):
        """Draw player-specific celebration elements"""
        # Player number display
        player_pulse = math.sin(t * 8.0) * 0.3 + 1.0
        player_font = get_font(int(28 * player_pulse))
        player_text = f"PLAYER {winner_player + 1}"

        # Player text glow
        for i in range(5):
            glow_alpha = int((1.0 - i / 5) * 120)
            player_glow = player_font.render(
                player_text, False, (*winner_color, glow_alpha)
            )
            player_glow_rect = player_glow.get_rect(center=(64 + i * 2, 100 + i * 2))
            self.mainDisplay.blit(player_glow, player_glow_rect)

        player_surface = player_font.render(player_text, False, winner_color)
        player_rect = player_surface.get_rect(center=(64, 100))
        self.mainDisplay.blit(player_surface, player_rect)

        # Player-specific victory symbol
        if winner_player == 0:
            # Player 1: Red star
            self._draw_victory_star((64, 120), winner_color, t)
        else:
            # Player 2: Blue lightning
            self._draw_victory_lightning((64, 120), winner_color, t)

    def _draw_victory_star(self, pos, color, t):
        """Draw victory star for Player 1"""
        star_pulse = math.sin(t * 6.0) * 0.3 + 1.0
        star_size = int(8 * star_pulse)

        # Draw 5-pointed star
        points = []
        for i in range(10):
            angle = (i * math.pi / 5) + t * 2.0
            radius = star_size if i % 2 == 0 else star_size // 2
            x = pos[0] + math.cos(angle) * radius
            y = pos[1] + math.sin(angle) * radius
            points.append((x, y))

        if len(points) >= 3:
            pygame.draw.polygon(self.mainDisplay, color, points)

    def _draw_victory_lightning(self, pos, color, t):
        """Draw victory lightning for Player 2"""
        lightning_pulse = math.sin(t * 8.0) * 0.4 + 1.0
        lightning_size = int(12 * lightning_pulse)

        # Draw lightning bolt
        lightning_points = [
            (pos[0], pos[1] - lightning_size),
            (pos[0] - 3, pos[1] - lightning_size // 3),
            (pos[0] + 3, pos[1] + lightning_size // 3),
            (pos[0], pos[1] + lightning_size),
        ]

        pygame.draw.lines(self.mainDisplay, color, False, lightning_points, 3)

    def _draw_firework_burst(self, x, y, t, winner_color):
        """Draw individual firework burst with winner's colors"""
        particles = 16
        for i in range(particles):
            angle = (i / particles) * 2 * math.pi
            distance = 20 + math.sin(t * 4.0 + i) * 10
            px = x + math.cos(angle) * distance
            py = y + math.sin(angle) * distance

            # Use winner's color with some variation
            if winner_color == (255, 100, 100):  # Player 1 (red)
                hue = (i * 22.5 + t * 200) % 60  # Red to orange range
            else:  # Player 2 (blue)
                hue = (200 + i * 22.5 + t * 200) % 60  # Blue to purple range

            r, g, b = self._hsv_to_rgb(hue, 0.9, 0.9)

            alpha = int((math.sin(t * 6.0 + i) * 0.5 + 0.5) * 255)
            size = int((math.sin(t * 3.0 + i) * 0.5 + 0.5) * 4) + 1

            particle = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            pygame.draw.circle(particle, (r, g, b, alpha), (size, size), size)
            self.mainDisplay.blit(particle, (int(px) - size, int(py) - size))

    def _draw_victory_crown(self, center, color, t):
        """Draw animated victory crown/star"""
        # Crown base
        crown_pulse = math.sin(t * 6.0) * 0.3 + 1.0
        crown_radius = int(30 * crown_pulse)

        # Crown glow
        for i in range(5):
            glow_alpha = int((1.0 - i / 5) * 100)
            pygame.draw.circle(
                self.mainDisplay, (*color, glow_alpha), center, crown_radius + i * 3
            )

        # Crown spikes
        spikes = 5
        for i in range(spikes):
            angle = (i / spikes) * 2 * math.pi + t * 2.0
            spike_length = 15 + math.sin(t * 4.0 + i) * 5
            spike_x = center[0] + math.cos(angle) * (crown_radius + spike_length)
            spike_y = center[1] + math.sin(angle) * (crown_radius + spike_length)

            # Draw spike
            pygame.draw.line(self.mainDisplay, color, center, (spike_x, spike_y), 3)
            pygame.draw.circle(
                self.mainDisplay, (255, 255, 255), (int(spike_x), int(spike_y)), 3
            )

    def _draw_victory_particles(self, center, color, t):
        """Draw victory particle effects"""
        particles = 20
        for i in range(particles):
            angle = (i / particles) * 2 * math.pi + t * 1.5
            radius = 40 + math.sin(t * 3.0 + i) * 20
            x = center[0] + math.cos(angle) * radius
            y = center[1] + math.sin(angle) * radius

            particle_alpha = int((math.sin(angle * 2 + t * 5.0) * 0.5 + 0.5) * 255)
            particle_size = int((math.sin(t * 4.0 + i) * 0.5 + 0.5) * 4) + 1

            particle = pygame.Surface(
                (particle_size * 2, particle_size * 2), pygame.SRCALPHA
            )
            pygame.draw.circle(
                particle,
                (*color, particle_alpha),
                (particle_size, particle_size),
                particle_size,
            )
            self.mainDisplay.blit(
                particle, (int(x) - particle_size, int(y) - particle_size)
            )

    def _draw_victory_trophy(self, center, color, t):
        """Draw animated victory trophy"""
        trophy_x = center[0]
        trophy_y = center[1] + 40

        # Trophy glow
        trophy_glow_alpha = int((math.sin(t * 5.0) * 0.4 + 0.6) * 100)
        pygame.draw.circle(
            self.mainDisplay, (*color, trophy_glow_alpha), (trophy_x, trophy_y), 12
        )

        # Trophy base
        trophy_pulse = math.sin(t * 4.0) * 0.2 + 1.0
        trophy_size = int(10 * trophy_pulse)

        # Trophy cup
        pygame.draw.circle(
            self.mainDisplay, (255, 215, 0), (trophy_x, trophy_y), trophy_size
        )
        pygame.draw.circle(
            self.mainDisplay, (255, 255, 255), (trophy_x, trophy_y), trophy_size - 2
        )

        # Trophy handle
        handle_points = [
            (trophy_x - trophy_size, trophy_y - trophy_size // 2),
            (trophy_x - trophy_size - 3, trophy_y - trophy_size // 2 - 5),
            (trophy_x - trophy_size - 3, trophy_y + trophy_size // 2 + 5),
            (trophy_x - trophy_size, trophy_y + trophy_size // 2),
        ]
        pygame.draw.polygon(self.mainDisplay, (255, 215, 0), handle_points)

        # Right handle
        handle_points = [
            (trophy_x + trophy_size, trophy_y - trophy_size // 2),
            (trophy_x + trophy_size + 3, trophy_y - trophy_size // 2 - 5),
            (trophy_x + trophy_size + 3, trophy_y + trophy_size // 2 + 5),
            (trophy_x + trophy_size, trophy_y + trophy_size // 2),
        ]
        pygame.draw.polygon(self.mainDisplay, (255, 215, 0), handle_points)

    def draw_game_complete_screen(self):
        """Draw game complete screen with epic victory based on total time"""
        # Calculate totals (already cumulative)
        p1_total = self.players[0].get_stage_time()
        p2_total = self.players[1].get_stage_time()

        # Determine winner color/text
        if self.single_player_mode:
            winner_color = (255, 100, 100)
            winner_text = "PLAYER 1"
        else:
            if p1_total < p2_total:
                winner_color = (255, 100, 100)
                winner_text = "PLAYER 1"
            elif p2_total < p1_total:
                winner_color = (100, 100, 255)
                winner_text = "PLAYER 2"
            else:
                winner_color = (200, 200, 200)
                winner_text = "IT'S A TIE"

        # In single player, keep the celebratory layout
        if self.single_player_mode:
            # Background celebration
            t = time.time() % 1000
            self._draw_victory_background(t, winner_color)
            self._draw_fireworks(t, winner_color)
            self._draw_victory_crown((64, 64), winner_color, t)
            # Winner text
            pulse = math.sin(t * 5.0) * 0.5 + 1.0
            title_font = get_font(int(26 * pulse))
            title = f"{winner_text} WINS!"
            shadow = title_font.render(title, False, (0, 0, 0))
            shadow_rect = shadow.get_rect(center=(66, 50))
            self.mainDisplay.blit(shadow, shadow_rect)
            title_surface = title_font.render(title, False, (255, 255, 255))
            title_rect = title_surface.get_rect(center=(64, 48))
            self.mainDisplay.blit(title_surface, title_rect)

            # Totals display with contrast background and shadow for readability
            score_font = get_font(16)
            # Single player: only show one line "Time used: {time}"
            totals_bg = pygame.Surface((128, 20), pygame.SRCALPHA)
            totals_bg.fill((0, 0, 0, 140))
            self.mainDisplay.blit(totals_bg, (0, 76))

            p1_text = f"Time used: {p1_total:.1f}s"
            p1_shadow = score_font.render(p1_text, False, (0, 0, 0))
            p1_surface = score_font.render(p1_text, False, (255, 255, 255))
            p1_rect = p1_surface.get_rect(center=(64, 86))
            self.mainDisplay.blit(p1_shadow, p1_rect.move(1, 1))
            self.mainDisplay.blit(p1_surface, p1_rect)
        else:
            # Two player: render table-style results aligned centers with winner highlight
            # Background
            self.mainDisplay.fill((45, 45, 45))

            # Column centers
            stage_cx = 16
            p1_cx = 64
            p2_cx = 108

            # Winner highlight rounded panel (reduced width by 10)
            winner_is_p1 = p1_total < p2_total
            panel_w = 50
            panel_h = 120
            panel_color = (255, 160, 60, 230) if winner_is_p1 else (100, 100, 255, 200)
            panel = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
            pygame.draw.rect(
                panel,
                panel_color,
                pygame.Rect(0, 0, panel_w, panel_h),
                border_radius=16,
            )
            panel_left = (
                (p1_cx - panel_w // 2) if winner_is_p1 else (p2_cx - panel_w // 2)
            )
            self.mainDisplay.blit(panel, (panel_left, 4))

            # Headers (center aligned per column)
            header_font = get_font(14)
            left_header = header_font.render("Stage", False, (230, 230, 230))
            p1_header = header_font.render("Player1", False, (255, 255, 255))
            p2_header = header_font.render("Player2", False, (230, 230, 230))
            self.mainDisplay.blit(
                left_header, left_header.get_rect(center=(stage_cx, 12))
            )
            self.mainDisplay.blit(p1_header, p1_header.get_rect(center=(p1_cx, 12)))
            self.mainDisplay.blit(p2_header, p2_header.get_rect(center=(p2_cx, 12)))

            # Rows (up to 5 stages to fit space)
            row_font = get_font(12)
            base_y = 26
            row_h = 18
            max_rows = min(
                5,
                max(len(self.players[0].stage_times), len(self.players[1].stage_times)),
            )
            for i in range(max_rows):
                row_cy = base_y + i * row_h
                # Stage number (left column centered)
                s_text = row_font.render(str(i + 1), False, (230, 230, 230))
                self.mainDisplay.blit(
                    s_text, s_text.get_rect(center=(stage_cx, row_cy))
                )

                # P1 time (center column centered)
                p1_val = (
                    self.players[0].stage_times[i]
                    if i < len(self.players[0].stage_times)
                    else 0.0
                )
                p1_text = row_font.render(f"{p1_val:.1f}s", False, (255, 255, 255))
                self.mainDisplay.blit(p1_text, p1_text.get_rect(center=(p1_cx, row_cy)))

                # P2 time (right column centered)
                p2_val = (
                    self.players[1].stage_times[i]
                    if i < len(self.players[1].stage_times)
                    else 0.0
                )
                p2_text = row_font.render(f"{p2_val:.1f}s", False, (230, 230, 230))
                self.mainDisplay.blit(p2_text, p2_text.get_rect(center=(p2_cx, row_cy)))

            # Totals row (center aligned)
            total_y = base_y + max_rows * row_h
            total_label = row_font.render("Total", False, (230, 230, 230))
            self.mainDisplay.blit(
                total_label, total_label.get_rect(center=(stage_cx, total_y))
            )

            p1_total_text = row_font.render(f"{p1_total:.1f}s", False, (255, 255, 255))
            self.mainDisplay.blit(
                p1_total_text, p1_total_text.get_rect(center=(p1_cx, total_y))
            )

            # P2 total centered with subtle shadow for emphasis (light text)
            p2_total_shadow = row_font.render(f"{p2_total:.1f}s", False, (0, 0, 0))
            p2_total_surface = row_font.render(
                f"{p2_total:.1f}s", False, (230, 230, 230)
            )
            self.mainDisplay.blit(
                p2_total_shadow,
                p2_total_shadow.get_rect(center=(p2_cx + 1, total_y + 1)),
            )
            self.mainDisplay.blit(
                p2_total_surface, p2_total_surface.get_rect(center=(p2_cx, total_y))
            )

            # Trophy under the highlighted winner column
            trophy_x = p1_cx if winner_is_p1 else p2_cx
            self._draw_victory_trophy((trophy_x, 106), (255, 200, 0), time.time())

        # No restart prompt on results screen

    def draw_scoreboard(self):
        """Draw scoreboard on secondary display"""
        if self.state == GameState.PLAYER_TURN:
            # Show current player's time during their turn
            current_player = self.players[self.current_player]
            current_time = current_player.get_stage_time()

            # Player color based on current player
            player_color = (
                (255, 100, 100) if self.current_player == 0 else (100, 100, 255)
            )

            # Player indicator in top left
            player_text = f"P{self.current_player + 1}"
            player_font = get_font(25)  # 16 + 3
            player_surface = player_font.render(player_text, False, player_color)
            player_rect = player_surface.get_rect(
                topleft=(2, -5)
            )  # Moved up by 5px (2 - 5 = -3)
            self.secondaryDisplay.blit(player_surface, player_rect)

            # Time display in bottom right
            time_text = f"{current_time:.1f}s"
            time_surface = self.font.render(time_text, False, player_color)
            time_rect = time_surface.get_rect(
                bottomright=(62, self.secondaryDisplay.get_height() + 4)
            )
            self.secondaryDisplay.blit(time_surface, time_rect)

            # Animated clock at bottom-left (2 FPS animation)
            if (
                len(self.clock_images) >= 2
                and self.clock_images[0] is not None
                and self.clock_images[1] is not None
            ):
                # Alternate between clock_1 and clock_2 at 2 FPS (every 0.5 seconds)
                frame_index = int(time.time() * 2) % 2
                clock_image = self.clock_images[frame_index]
                if clock_image is not None:
                    clock_y = (
                        self.secondaryDisplay.get_height() - clock_image.get_height()
                    )
                    self.secondaryDisplay.blit(clock_image, (2, clock_y))

            # Darts left in top-right as icons (remove from leftmost)
            darts_left = max(0, 3 - current_player.hit_count)
            # Determine dart image color based on player
            dart_color_name = "red" if self.current_player == 0 else "blue"
            dart_image = self.dart_images.get(dart_color_name)

            if dart_image is not None:
                # Use image-based darts
                dart_width = dart_image.get_width()
                base_y = 2
                right_edge = 62  # 2px right margin on 64px-wide display
                spacing = 8
                # Draw right-justified so the leftmost disappears first
                for i in range(darts_left):
                    icon_x = right_edge - dart_width - i * spacing
                    self.secondaryDisplay.blit(dart_image, (icon_x, base_y))
            else:
                # Fallback to drawn darts if image not available
                icon_width = 6
                base_y = 2
                right_edge = 62  # 2px right margin on 64px-wide display
                spacing = 8
                # Draw right-justified so the leftmost disappears first
                for i in range(darts_left):
                    icon_x = right_edge - icon_width - i * spacing
                    self._draw_dart_icon(
                        self.secondaryDisplay, icon_x, base_y, player_color
                    )
        else:
            if self.single_player_mode:
                # Single-player: show accumulated time and stage
                small_font = get_font(12)
                time_font = get_font(14)

                total_time = self.players[0].get_stage_time()
                p1_color = (255, 100, 100)

                # Header "P1" in red
                header_surface = small_font.render("P1", False, p1_color)
                header_rect = header_surface.get_rect(center=(32, 6))
                self.secondaryDisplay.blit(header_surface, header_rect)

                # Time in red
                time_text = f"{total_time:.1f}s"
                time_surface = time_font.render(time_text, False, p1_color)
                time_rect = time_surface.get_rect(center=(32, 16))
                self.secondaryDisplay.blit(time_surface, time_rect)

                # Stage in neutral
                stage_text = f"Stage {self.current_stage}"
                stage_surface = small_font.render(stage_text, False, (180, 180, 180))
                stage_rect = stage_surface.get_rect(center=(32, 26))
                self.secondaryDisplay.blit(stage_surface, stage_rect)
            else:
                # Two-player: show header, both total times, and stage with colors
                small_font = get_font(10)
                time_font = get_font(12)

                p1_color = (255, 100, 100)
                p2_color = (100, 100, 255)

                # Header: P1 (red) on left, P2 (blue) on right
                p1_header = small_font.render("P1", False, p1_color)
                p1_header_rect = p1_header.get_rect(center=(16, 6))
                self.secondaryDisplay.blit(p1_header, p1_header_rect)

                p2_header = small_font.render("P2", False, p2_color)
                p2_header_rect = p2_header.get_rect(center=(48, 6))
                self.secondaryDisplay.blit(p2_header, p2_header_rect)

                # Total times for both players in their colors
                p1_time = self.players[0].get_stage_time()
                p2_time = self.players[1].get_stage_time()

                p1_time_surface = time_font.render(f"{p1_time:.1f}", False, p1_color)
                p1_time_rect = p1_time_surface.get_rect(center=(16, 16))
                self.secondaryDisplay.blit(p1_time_surface, p1_time_rect)

                p2_time_surface = time_font.render(f"{p2_time:.1f}", False, p2_color)
                p2_time_rect = p2_time_surface.get_rect(center=(48, 16))
                self.secondaryDisplay.blit(p2_time_surface, p2_time_rect)

                # Stage line in neutral
                stage_text = f"Stage {self.current_stage}"
                stage_surface = small_font.render(stage_text, False, (180, 180, 180))
                stage_rect = stage_surface.get_rect(center=(32, 26))
                self.secondaryDisplay.blit(stage_surface, stage_rect)
