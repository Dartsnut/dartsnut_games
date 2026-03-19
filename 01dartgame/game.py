import numpy as np
import pygame
import random
import os

from dartboard import Dartboard
from game_modes import StandardMode, CricketMode
from scoreboard import Scoreboard
from game_state import GameState, GameStateEnum, TurnEffectType
from state_renderer import StateRenderer

from pydartsnut import Dartsnut

engine = Dartsnut()


class DartGame:
    """Main game class that orchestrates all game components"""

    def __init__(self, initial_game_mode=None):
        pygame.init()
        # Initialize audio (safe if mixer already initialized)
        self._audio_ready = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            self._audio_ready = True
        except Exception as e:
            print(f"[DEBUG] Audio init failed: {e}")
            self._audio_ready = False

        # Display setup
        self.WIDTH, self.HEIGHT = 128, 128
        self.screen = pygame.display.set_mode((128, 160), pygame.SRCALPHA)
        self.clock = pygame.time.Clock()
        self.FPS = 60

        # Audio assets
        self.sfx = {}
        self.played_victory_sound = False
        self._init_audio_assets()

        # Game components
        self.dartboard = Dartboard()
        self.scoreboard = Scoreboard()
        self.state_renderer = StateRenderer(self.screen, self.dartboard.surface)

        # Game state management
        self.game_state = GameState(initial_game_mode=initial_game_mode)

        # Transient UI animations (e.g., floating score text)
        self.floating_texts = (
            []
        )  # List[Dict]: {text, start, end, hold, move, age, color, font_size}

        # Big-hit celebration animation state
        self.big_hit_active = False
        self.big_hit_timer = 0
        self.big_hit_duration = 90  # 1.5s at 60 FPS
        self.big_hit_center = (64, 64)
        self.big_hit_particles = []

        # Start in startup state (will show red screen)
        # Game will transition to playing when any button is pressed

        # Initialize display
        self.update_frame_buffer()

    def switch_game_mode(self):
        """Switch between game modes"""
        self.game_state.switch_game_mode()
        # Clear any highlighted sector when switching modes
        self.dartboard.clear_highlight()
        self._update_scoreboard()

    def reset_game(self):
        """Reset the game to initial state"""
        self.game_state.reset_game()
        # Clear any highlighted sector when resetting
        self.dartboard.clear_highlight()
        self._update_scoreboard()

    def _update_scoreboard(self):
        """Update the scoreboard display"""
        game_info = self.game_state.get_game_info()
        self.scoreboard.draw(
            game_info["current_player"],
            [p.score for p in game_info["players"]],
            game_info["players"][game_info["current_player"]].shots,
            game_info["game_mode"],
            (
                game_info["players"][game_info["current_player"]].hits
                if isinstance(game_info["game_mode"], CricketMode)
                else None
            ),
        )

    def update_frame_buffer(self):
        """Update the frame buffer and display"""
        self.screen.fill((0, 0, 0))

        # Play victory sound once on entering GAME_OVER
        if self.game_state.current_state == GameStateEnum.GAME_OVER:
            if not self.played_victory_sound:
                self._play_sfx("victory")
                try:
                    pygame.mixer.music.fadeout(500)
                except Exception:
                    pass
                self.played_victory_sound = True
        else:
            # Reset flag when not in game over
            self.played_victory_sound = False

        # Handle startup and settings states - render onto dartboard surface then composite
        if self.game_state.current_state in [
            GameStateEnum.STARTUP,
            GameStateEnum.SETTINGS,
        ]:
            # Clear dartboard area
            self.dartboard.surface.fill((0, 0, 0, 0))
            # Render state into dartboard surface
            game_info = self.game_state.get_game_info()
            game_info["game_state"] = (
                self.game_state
            )  # Pass game_state for settings navigation
            self.state_renderer.render_state(game_info)
            # Composite dartboard surface to screen
            self.screen.blits(
                [
                    (self.dartboard.surface, (0, 0)),
                ]
            )
            pygame.display.flip()
            # Update dartsnut frame buffer for startup/settings screen as well
            engine.update_frame_buffer(
                np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
            )
            return

        # Normal game rendering for other states
        # Update animations
        self.dartboard.update_retro_effect()
        self.dartboard.update_shake()
        self._update_floating_texts()
        self._update_big_hit_animation()

        # Draw dartboard and scoreboard with shake offset applied to the board area
        shake_offset = self.dartboard.get_shake_offset()
        self.screen.blit(self.dartboard.surface, shake_offset)
        self.screen.blit(self.scoreboard.surface, (0, 128))

        # Draw retro effect overlay on the dartboard area (respect shake offset)
        self.dartboard.draw_retro_effect(self.screen, offset=shake_offset)

        # If waiting for A to continue (3 darts thrown), draw rotary highlight BEFORE text overlay
        current_player = self.game_state.current_player
        current_player_data = self.game_state.get_current_player_data()
        if len(current_player_data.shots) >= 3:
            next_player = 1 - current_player
            highlight_color = (255, 0, 0) if next_player == 0 else (0, 128, 255)
            shake_offset = self.dartboard.get_shake_offset()
            self.dartboard.draw_rotary_highlight(
                self.screen, highlight_color, offset=shake_offset
            )

        # Draw one-shot rotary effect for valid hits (if active)
        self.dartboard.draw_rotary_once(self.screen, offset=shake_offset)

        # Render state-specific overlays (drawn after rotary highlight so text appears on top)
        game_info = self.game_state.get_game_info()
        game_info["game_state"] = (
            self.game_state
        )  # Pass game_state for settings navigation
        self.state_renderer.render_state(game_info)

        # Draw big-hit celebration behind transient texts
        self._draw_big_hit_animation()

        # Draw transient UI overlays (on top of state overlays)
        self._draw_floating_texts()

        pygame.display.flip()

        # Update dartsnut frame buffer
        engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(self.screen), (1, 0, 2))
        )

    def handle_dart_hits(self):
        """Process dart hits and update game state"""
        # Completely ignore dart hits in startup state
        hits = engine.get_dart_hits()
        current_state = self.game_state.current_state

        if current_state != GameStateEnum.PLAYING:
            return
        # hits is now a list of tuples (dart_index, x, y)
        for dart_index, x, y in hits:
            print(f"[DEBUG] Processing dart hit at ({x}, {y})")

            if not (0 <= x < 128 and 0 <= y < 128):
                print(f"[DEBUG] Dart hit out of bounds: ({x}, {y})")
                # Shake the board for out-of-bounds hits
                self.dartboard.trigger_shake()
                # Count as a thrown dart worth zero
                current_player_data = self.game_state.get_current_player_data()
                current_player_data.shots.append(0)
                self._play_sfx("miss")
                # Update scoreboard immediately
                self._update_scoreboard()
                return

            score = self.dartboard.get_score(x, y, self.game_state.game_mode)
            print(f"[DEBUG] Dart hit score: {score}")

            if score <= 0:
                print(f"[DEBUG] Invalid score {score} - outside the board — shaking")
                # Shake the board for hits outside the playable rings
                self.dartboard.trigger_shake()
                # Count as a thrown dart worth zero
                current_player_data = self.game_state.get_current_player_data()
                current_player_data.shots.append(0)
                self._play_sfx("miss")
                # Update scoreboard immediately
                self._update_scoreboard()
                return

            # In Cricket mode, only 20–15 and bull (25 or 50) are valid hits.
            # Treat all other sectors as a miss worth 0 and do not highlight.
            if isinstance(self.game_state.game_mode, CricketMode):
                valid = False
                if score in (25, 50):
                    valid = True
                else:
                    for t in (20, 19, 18, 17, 16, 15):
                        if score in (t, t * 2, t * 3):
                            valid = True
                            break
                if not valid:
                    print(
                        f"[DEBUG] Cricket: score {score} is not a valid sector (20–15 or bull) → counting as 0"
                    )
                    # Trigger miss animation (shake) just like an out-of-bounds/miss
                    self.dartboard.trigger_shake()
                    current_player_data = self.game_state.get_current_player_data()
                    current_player_data.shots.append(0)
                    self._play_sfx("miss")
                    # Update scoreboard immediately and bail from processing this hit
                    self._update_scoreboard()
                    return

            # Highlight the sector that was hit (skip if treated as miss above)
            sector_index = self.dartboard.get_sector_index(x, y)
            if sector_index >= 0:
                print(f"[DEBUG] Highlighting sector {sector_index}")
                self.dartboard.highlight_sector(sector_index)

            # Trigger retro effect when dart hits, centered on hit location
            self.dartboard.trigger_retro_effect(x, y)

            # Enforce Double-In per player: if enabled and this player has not yet
            # hit an opening double, their first scoring dart must be a double
            # (double ring or double bull). If not, end their turn immediately
            # without applying score, and prompt to switch. Once a player hits
            # a valid opening double, normal play continues for that player.
            if isinstance(self.game_state.game_mode, StandardMode) and (
                getattr(self.game_state.game_mode, "in_option", "single") == "double"
            ):
                current_player_data = self.game_state.get_current_player_data()
                if not getattr(current_player_data, "double_in_satisfied", False):
                    # Determine if hit was a double using sector index
                    # sector_index: 0 = double bull, 1 = single bull, 2.. = ring parts per sector
                    # part = (idx - 2) % 4; part 3 == double ring
                    is_double_hit = (sector_index == 0) or (
                        sector_index >= 2 and ((sector_index - 2) % 4) == 3
                    )

                    if not is_double_hit:
                        print(
                            f"[DEBUG] Double-In active: player must start on a double → treating as miss"
                        )
                        # Record the shot as a miss (0 points) for display
                        current_player_data.shots.append(0)
                        # Trigger miss animation (shake) to indicate invalid hit
                        self.dartboard.trigger_shake()
                        self._play_sfx("miss")
                        # Update scoreboard and continue with turn
                        self._update_scoreboard()
                        return
                    else:
                        # Opening double satisfied for this player
                        current_player_data.double_in_satisfied = True
                # If we've already thrown the opening dart in this game, do nothing here

            # Enforce Double-Out and proper bust behavior for 01 games
            if isinstance(self.game_state.game_mode, StandardMode) and (
                getattr(self.game_state.game_mode, "out_option", "single") == "double"
            ):
                current_player_data = self.game_state.get_current_player_data()
                remaining_before = current_player_data.score
                # Compute turn start score as remaining + valid shots scored this turn
                turn_start_score = remaining_before + sum(current_player_data.shots)
                would_new_score = remaining_before - score

                # Determine if the current hit is a double
                is_double_hit = (sector_index == 0) or (
                    sector_index >= 2 and ((sector_index - 2) % 4) == 3
                )

                # Bust conditions under double-out:
                # - Score would go below 0 (standard bust)
                # - Score would become 1 (no checkout possible with double-out)
                # - Score would become 0 but the dart was NOT a double
                if (
                    would_new_score < 0
                    or would_new_score == 1
                    or (would_new_score == 0 and not is_double_hit)
                ):
                    if would_new_score == 0 and not is_double_hit:
                        print(
                            f"[DEBUG] Double-Out active: finishing dart was not a double → BUST (ending turn)"
                        )
                    elif would_new_score == 1:
                        print(
                            f"[DEBUG] Double-Out active: would leave 1 → BUST (ending turn)"
                        )
                    else:
                        print(
                            f"[DEBUG] Bust detected (score would be {would_new_score}) → reverting to start-of-turn and ending turn"
                        )

                    # Restore score based on configuration
                    if self.game_state.bust_restore_to_start_of_turn:
                        # Restore to start of turn score
                        current_player_data.score = turn_start_score
                        print(
                            f"[DEBUG] Bust detected - restored score to start of turn: {current_player_data.score}"
                        )
                    else:
                        # Restore to pre-bust (before this dart) - current behavior
                        current_player_data.score = remaining_before
                        print(
                            f"[DEBUG] Bust detected - restored score to pre-bust: {current_player_data.score}"
                        )

                    # Record this busted dart as 0 points (counts as thrown)
                    current_player_data.shots.append(0)
                    # Fill remaining darts to mark turn finished and show continue overlay
                    while len(current_player_data.shots) < 3:
                        current_player_data.shots.append(0)

                    # Trigger bust effect
                    import time

                    self.game_state.turn_effects.add_effect(
                        TurnEffectType.BUST,
                        self.game_state.current_player,
                        time.time(),
                        "BUST!",
                        (255, 0, 0),  # Red
                    )
                    # Play bust sound effect
                    self._play_sfx("bust")

                    # Update scoreboard and wait for A to switch player
                    self._update_scoreboard()

                    # Check for bust effects and auto-switch after completion
                    self._check_bust_auto_switch()
                    return

            # Process shot through state manager
            success, shot_sound = self.game_state.process_shot(score, x, y)
            if success:
                print(f"[DEBUG] Shot processed successfully - updating scoreboard")

                # Play shot-specific sound (e.g., bust sound)
                if shot_sound:
                    self._play_sfx(shot_sound)
                # For Cricket, ensure effects only for valid sectors; play hit SFX now
                if isinstance(self.game_state.game_mode, CricketMode):
                    is_valid_cricket = False
                    if score in (25, 50):
                        is_valid_cricket = True
                    else:
                        for t in (20, 19, 18, 17, 16, 15):
                            if score in (t, t * 2, t * 3):
                                is_valid_cricket = True
                                break

                    if not is_valid_cricket:
                        # Should not happen because we filtered earlier, but guard anyway: no effects
                        self._update_scoreboard()
                        return

                    # Valid Cricket hit: play SFX and show effects
                    self._play_sfx("hit")
                    self._update_scoreboard()
                    current_player = self.game_state.current_player
                    current_color = (
                        (255, 0, 0) if current_player == 0 else (0, 128, 255)
                    )
                    self.dartboard.trigger_rotary_once(current_color)
                    current_player_data = self.game_state.get_current_player_data()
                    shot_index = max(0, len(current_player_data.shots) - 1)
                    self._create_floating_score_text(score, x, y, shot_index)
                    if score >= 60:
                        self._play_sfx("highscore")
                        self._trigger_big_hit_animation(x, y)
                else:
                    # Standard/x01: normal effects
                    self._play_sfx("hit")
                    self._update_scoreboard()
                    current_player = self.game_state.current_player
                    current_color = (
                        (255, 0, 0) if current_player == 0 else (0, 128, 255)
                    )
                    self.dartboard.trigger_rotary_once(current_color)
                    current_player_data = self.game_state.get_current_player_data()
                    shot_index = max(0, len(current_player_data.shots) - 1)
                    self._create_floating_score_text(score, x, y, shot_index)
                    if score >= 60:
                        self._play_sfx("highscore")
                        self._trigger_big_hit_animation(x, y)

                # Check if player finished their turn and handle turn end effects
                current_player_data = self.game_state.get_current_player_data()
                if len(current_player_data.shots) >= 3:
                    # Check for turn-end effects, but delay if 60 points effect is active
                    if self.big_hit_active:
                        # Delay turn end effects until after 60 points effect finishes
                        delay_seconds = (
                            self.big_hit_timer / 60.0
                        )  # Convert frames to seconds
                        print(
                            f"[DEBUG] Delaying turn end effects by {delay_seconds:.2f}s due to 60 points effect"
                        )
                        sound_name = self.game_state._check_turn_end_effects(
                            delay_seconds
                        )
                    else:
                        # No 60 points effect, show turn end effects immediately
                        sound_name = self.game_state._check_turn_end_effects()

                    # Play sound effect if one was returned
                    if sound_name:
                        self._play_sfx(sound_name)

                # Check for bust effects and auto-switch after completion
                self._check_bust_auto_switch()
            else:
                print(f"[DEBUG] Shot processing failed")

    def _create_floating_score_text(
        self, score: int, hit_x: int, hit_y: int, shot_index: int
    ) -> None:
        """Spawn a floating score text at (hit_x, hit_y) that moves to the scoreboard slot.

        shot_index: 0, 1, or 2 determines target position in the scoreboard.
        """
        # Clamp shot index
        slot = max(0, min(2, shot_index))

        # Determine target position on the screen for the scoreboard shots
        scoreboard_slot_positions = {0: (16, 7), 1: (16, 17), 2: (16, 27)}
        target_local = scoreboard_slot_positions.get(slot, (16, 27))
        target_screen_pos = (target_local[0], 128 + target_local[1])

        # Start at the hit position on the dartboard area. Account for current shake at creation time.
        shake_offset = self.dartboard.get_shake_offset()
        start_screen_pos = (int(hit_x + shake_offset[0]), int(hit_y + shake_offset[1]))

        # Configure animation timings
        hold_frames = 18  # show at hit point a bit longer
        move_frames = 48  # move more slowly to the scoreboard

        # Determine font size: bigger for normal, even bigger for 60+
        font_size = 24
        if isinstance(score, int) and score >= 60:
            font_size = 32

        # Store animation entry, including the initial shake offset so we can stay anchored during hold
        self.floating_texts.append(
            {
                "text": str(score),
                "start": start_screen_pos,
                "end": target_screen_pos,
                "hold": hold_frames,
                "move": move_frames,
                "age": 0,
                "color": (255, 255, 255),  # white
                "font_size": font_size,
                "shake0": (shake_offset[0], shake_offset[1]),
            }
        )

    def _get_font(self, size: int) -> pygame.font.Font:
        """Load Micro5.ttf or a matching system font; fall back to default."""
        try:
            matched = pygame.font.match_font("Micro5")
        except Exception:
            matched = None
        if matched:
            return pygame.font.Font(matched, size)

        # Try bundled font next to this file
        try:
            font_path = os.path.join(os.path.dirname(__file__), "Micro5.ttf")
            if os.path.exists(font_path):
                return pygame.font.Font(font_path, size)
        except Exception:
            pass

        # Fallback
        return pygame.font.Font(None, size)

    def _update_floating_texts(self) -> None:
        """Advance timers and remove finished floating texts."""
        if not self.floating_texts:
            return

        remaining = []
        for entry in self.floating_texts:
            entry["age"] += 1
            total = entry["hold"] + entry["move"]
            if entry["age"] <= total:
                remaining.append(entry)
        self.floating_texts = remaining

    def _draw_floating_texts(self) -> None:
        """Draw active floating score texts on the screen."""
        if not self.floating_texts:
            return

        for entry in self.floating_texts:
            age = entry["age"]
            hold = entry["hold"]
            move = entry["move"]
            start_x, start_y = entry["start"]
            end_x, end_y = entry["end"]

            if age <= hold:
                # Keep anchored to the dartboard by compensating for shake changes during hold
                cur_shake = self.dartboard.get_shake_offset()
                ox0, oy0 = entry.get("shake0", (0, 0))
                dx, dy = cur_shake[0] - ox0, cur_shake[1] - oy0
                x, y = start_x + dx, start_y + dy
            else:
                t = min(1.0, (age - hold) / max(1, move))
                # Smooth ease-in-out (smoothstep)
                ease = 3 * t * t - 2 * t * t * t
                x = int(round(start_x + (end_x - start_x) * ease))
                y = int(round(start_y + (end_y - start_y) * ease))

            # Fade out slightly during movement
            alpha = (
                255
                if age <= hold
                else int(255 * (1 - min(1.0, (age - hold) / max(1, move))))
            )

            font = self._get_font(entry["font_size"])
            text_surface = font.render(entry["text"], False, entry["color"])
            if alpha < 255:
                text_surface.set_alpha(alpha)
            text_rect = text_surface.get_rect(center=(x, y))
            self.screen.blit(text_surface, text_rect)

    def _trigger_big_hit_animation(self, hit_x: int, hit_y: int) -> None:
        """Start a slick full-screen celebration centered near the hit location."""
        self.big_hit_active = True
        self.big_hit_timer = self.big_hit_duration
        # Anchor center to current on-screen position of the hit (respect shake)
        shake_offset = self.dartboard.get_shake_offset()
        self.big_hit_center = (
            int(hit_x + shake_offset[0]),
            int(hit_y + shake_offset[1]),
        )
        # Spawn confetti particles radially from center
        self.big_hit_particles = []
        self._spawn_big_hit_particles(count=60)

    def _spawn_big_hit_particles(self, count: int = 50) -> None:
        palette = [
            (255, 255, 255),  # white
            (255, 215, 0),  # gold
            (0, 200, 255),  # cyan
            (255, 80, 120),  # pink
            (120, 255, 90),  # green
            (255, 160, 0),  # orange
        ]
        cx, cy = self.big_hit_center
        for _ in range(count):
            angle = random.uniform(0, 2 * np.pi)
            speed = random.uniform(1.2, 2.8)
            vx = speed * np.cos(angle)
            vy = speed * np.sin(angle) - random.uniform(0.0, 1.2)
            size = random.randint(1, 3)
            color = random.choice(palette)
            life = random.randint(40, 90)
            self.big_hit_particles.append(
                {
                    "x": float(cx),
                    "y": float(cy),
                    "vx": float(vx),
                    "vy": float(vy),
                    "size": size,
                    "color": color,
                    "life": life,
                    "age": 0,
                    "spin": random.uniform(-0.2, 0.2),
                }
            )

    def _update_big_hit_animation(self) -> None:
        if not self.big_hit_active:
            return
        self.big_hit_timer -= 1
        # Update particles with simple physics
        remaining_particles = []
        for p in self.big_hit_particles:
            p["age"] += 1
            if p["age"] >= p["life"]:
                continue
            # Gravity and slight drag
            p["vy"] += 0.06
            p["vx"] *= 0.995
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            remaining_particles.append(p)
        self.big_hit_particles = remaining_particles

        if self.big_hit_timer <= 0 and not self.big_hit_particles:
            self.big_hit_active = False

    def _draw_big_hit_animation(self) -> None:
        if not self.big_hit_active:
            return

        # Create a full-screen effect surface
        effect = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)

        # Global flash that eases out
        t = 1.0 - (self.big_hit_timer / max(1, self.big_hit_duration))
        flash_alpha = int(max(0, 180 * (1 - t)))
        if flash_alpha > 0:
            effect.fill((255, 255, 255, flash_alpha))

        # Expanding ring burst from center
        cx, cy = self.big_hit_center
        ring_progress = 1.0 - (self.big_hit_timer / max(1, self.big_hit_duration))
        for i in range(3):
            rp = (ring_progress + i * 0.12) % 1.0
            radius = int(8 + rp * 100)
            alpha = int(max(0, 160 * (1 - rp)))
            if alpha > 0:
                pygame.draw.circle(effect, (255, 215, 0, alpha), (cx, cy), radius, 2)

        # Draw confetti particles
        for p in self.big_hit_particles:
            # Fade with age
            pa = 1.0 - (p["age"] / p["life"])
            a = int(max(0, min(255, 255 * pa)))
            color = (*p["color"][:3], a)
            rect = pygame.Rect(
                int(p["x"]) - p["size"],
                int(p["y"]) - p["size"],
                p["size"] * 2,
                p["size"] * 2,
            )
            pygame.draw.rect(effect, color, rect)

        # Add subtle vignette to feel slick
        vignette = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        edge_alpha = int(120 * (1 - ring_progress))
        if edge_alpha > 0:
            pygame.draw.rect(
                vignette, (0, 0, 0, edge_alpha), (0, 0, self.WIDTH, self.HEIGHT), 8
            )
        effect.blit(vignette, (0, 0))

        # Composite effect
        self.screen.blit(effect, (0, 0))

    def handle_buttons(self):
        """Process button inputs (event-based: one-shot per press)."""
        button_events = engine.get_button_events()

        # Debug: Log button events
        if any(button_events.values()):
            print(
                f"[DEBUG] Button events: A={button_events.get('btn_a')}, B={button_events.get('btn_b')}"
            )

        # Handle startup state - A button starts the game, B button shows settings (x01 only)
        if self.game_state.current_state == GameStateEnum.STARTUP:
            if button_events.get("btn_a"):  # A button starts the game
                print(f"[DEBUG] Starting game from startup state (A button)")
                self._play_sfx("start")
                # Start background music if available
                if getattr(self.game_state, "bgm_enabled", True):
                    self._start_bgm()
                self.game_state.start_game()
                # Restore dartboard rendering after startup overlay
                self.dartboard.clear_highlight()
                self._update_scoreboard()
                return
            elif button_events.get("btn_b"):  # B button shows settings for x01 only
                if isinstance(self.game_state.game_mode, StandardMode):
                    print(
                        f"[DEBUG] B button pressed in startup - showing settings (x01)"
                    )
                    self._play_sfx("button")
                    self.game_state.show_settings()
                else:
                    print(
                        f"[DEBUG] B button pressed in startup - settings disabled for Cricket mode"
                    )
                    # Optional: play a soft beep to indicate no-op
                    self._play_sfx("button")
                return

        # Handle settings state - A button goes back, arrows navigate
        if self.game_state.current_state == GameStateEnum.SETTINGS:
            if button_events.get("btn_a"):  # A button goes back to startup
                print(f"[DEBUG] A button pressed in settings - going back to startup")
                self._play_sfx("button")
                self.game_state.back_to_startup()
                return
            elif button_events.get("btn_up"):  # Up arrow - navigate up in settings
                print(f"[DEBUG] Up arrow pressed in settings - navigating up")
                self._play_sfx("button")
                self.game_state.navigate_settings_up()
                return
            elif button_events.get("btn_down"):  # Down arrow - navigate down in settings
                print(f"[DEBUG] Down arrow pressed in settings - navigating down")
                self._play_sfx("button")
                self.game_state.navigate_settings_down()
                return
            elif button_events.get("btn_left"):  # Left arrow - previous value
                print(f"[DEBUG] Left arrow pressed in settings - previous value")
                self._play_sfx("button")
                self.game_state.navigate_settings_left()
                # Apply BGM state immediately if changed
                if getattr(self.game_state, "bgm_enabled", True):
                    self._start_bgm()
                else:
                    self._stop_bgm()
                return
            elif button_events.get("btn_right"):  # Right arrow - next value
                print(f"[DEBUG] Right arrow pressed in settings - next value")
                self._play_sfx("button")
                self.game_state.navigate_settings_right()
                # Apply BGM state immediately if changed
                if getattr(self.game_state, "bgm_enabled", True):
                    self._start_bgm()
                else:
                    self._stop_bgm()
                return

        # Handle bust continue state - A button continues to player switch
        if self.game_state.current_state == GameStateEnum.BUST_CONTINUE:
            if button_events.get("btn_a"):  # A button continues after bust
                print(f"[DEBUG] A button pressed in bust continue - switching player")
                self._play_sfx("button")
                # Clear any active turn effects before switching
                self.game_state.turn_effects.clear_all_effects()
                # Transition to player switch state (which will handle the actual player switching)
                self.game_state.change_state(GameStateEnum.PLAYER_SWITCH)
                # Clear any highlighted sector when switching players
                self.dartboard.clear_highlight()
                self._update_scoreboard()
                return

        if button_events.get("btn_a"):  # A button - switch player
            # Only allow player switching if current player has finished their turn (3 darts)
            current_player_data = self.game_state.get_current_player_data()
            print(
                f"[DEBUG] A button pressed - switching player ({len(current_player_data.shots)} darts thrown)"
            )
            self._play_sfx("button")

            # Clear any active turn effects before switching
            self.game_state.turn_effects.clear_all_effects()

            self.game_state.switch_player()
            # Clear any highlighted sector when switching players
            self.dartboard.clear_highlight()
            self._update_scoreboard()

        if button_events.get("btn_b"):  # B button - reset game
            print(f"[DEBUG] B button pressed - resetting game")
            self._play_sfx("button")
            self.reset_game()
            # Restart background music when resetting
            if getattr(self.game_state, "bgm_enabled", True):
                self._start_bgm()

    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get([pygame.QUIT]):
            if event.type == pygame.QUIT:
                return False
        return True

    def run(self):
        """Main game loop"""
        print(
            f"[DEBUG] Starting game loop in {self.game_state.current_state.value} state"
        )

        # Initial setup - only update scoreboard if not in startup state
        if self.game_state.current_state != GameStateEnum.STARTUP:
            print(f"[DEBUG] Initial scoreboard update")
            self._update_scoreboard()
        else:
            print(f"[DEBUG] Skipping initial scoreboard update (startup state)")
        self.update_frame_buffer()

        running = True
        frame_count = 0
        while running:
            frame_count += 1

            running = self.handle_events()
            self.handle_dart_hits()
            self.handle_buttons()

            # Check for bust effects and auto-switch after completion
            self._check_bust_auto_switch()

            self.clock.tick(self.FPS)
            self.update_frame_buffer()

        print(f"[DEBUG] Game loop ended")
        pygame.quit()

    def _init_audio_assets(self) -> None:
        """Load audio files if available and start BGM on startup."""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        sound_dir = os.path.join(base_dir, "sound")
        if not self._audio_ready or not os.path.isdir(sound_dir):
            return

        def load(name: str, filename: str):
            path = os.path.join(sound_dir, filename)
            if os.path.exists(path):
                try:
                    self.sfx[name] = pygame.mixer.Sound(path)
                except Exception as e:
                    print(f"[DEBUG] Failed to load sound {filename}: {e}")

        load("button", "button.mp3")
        load("start", "start.mp3")
        load("hit", "hit.mp3")
        load("miss", "miss.mp3")
        load("victory", "victory.mp3")
        # File is named 'hightscore.mp3' in repo
        load("highscore", "hightscore.mp3")
        # Turn end effect sounds
        load("bust", "bust.mp3")
        load("hattrick", "hattrick.mp3")
        load("highton", "highton.mp3")
        load("lowton", "lowton.mp3")
        load("ton", "ton.mp3")

        # Start BGM if available
        bgm_path = os.path.join(sound_dir, "bgm.mp3")
        try:
            if os.path.exists(bgm_path):
                pygame.mixer.music.load(bgm_path)
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1)
        except Exception as e:
            print(f"[DEBUG] Failed to start BGM: {e}")

    def _start_bgm(self) -> None:
        if not self._audio_ready:
            return
        try:
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)
        except Exception:
            pass

    def _stop_bgm(self) -> None:
        """Stop background music"""
        if not self._audio_ready:
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def _play_sfx(self, name: str) -> None:
        if not self._audio_ready:
            return
        # Respect SFX setting
        if hasattr(self, "game_state") and not getattr(
            self.game_state, "sfx_enabled", True
        ):
            return
        s = self.sfx.get(name)
        if s is None:
            return
        try:
            s.set_volume(0.7)
            s.play()
        except Exception:
            pass

    def _check_bust_auto_switch(self) -> None:
        """Check for bust effects and show switch player screen after completion"""
        import time

        current_time = time.time()

        # Check if there are any active bust effects
        active_effects = self.game_state.turn_effects.get_active_effects()
        bust_effects = [
            effect
            for effect in active_effects
            if effect.effect_type == TurnEffectType.BUST
        ]

        if bust_effects:
            # Check if any bust effect has just finished
            for effect in bust_effects:
                if not effect.is_active(current_time):
                    # Bust effect has finished, show continue prompt
                    print(f"[DEBUG] Bust effect finished - showing continue prompt")
                    self.game_state.turn_effects.clear_all_effects()
                    # Clear any highlighted sector
                    self.dartboard.clear_highlight()
                    # Transition to bust continue state to show the continue prompt
                    self.game_state.change_state(GameStateEnum.BUST_CONTINUE)
                    self._update_scoreboard()
                    return
