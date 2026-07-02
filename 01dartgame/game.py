import numpy as np
import pygame
import random
import os
from typing import Dict, List, Optional, Tuple

from dartboard import Dartboard
from game_modes import StandardMode
from scoreboard import Scoreboard
from game_state import GameState, GameStateEnum, TurnEffectType
from state_renderer import StateRenderer

from pydartsnut import Dartsnut

engine = Dartsnut()

# DARTSLIVE-style rating bands (1-18) mapped to gameplay parameters.
# Values are intentionally conservative and can be tuned later.
AI_RATING_PROFILES: Dict[int, Dict[str, float]] = {
    # C
    1: {"accuracy": 0.28, "neighbor_miss": 0.44, "ring_miss": 0.18, "full_miss": 0.10},
    # CC
    2: {"accuracy": 0.32, "neighbor_miss": 0.42, "ring_miss": 0.18, "full_miss": 0.08},
    3: {"accuracy": 0.36, "neighbor_miss": 0.40, "ring_miss": 0.18, "full_miss": 0.06},
    # B
    4: {"accuracy": 0.40, "neighbor_miss": 0.38, "ring_miss": 0.18, "full_miss": 0.04},
    5: {"accuracy": 0.44, "neighbor_miss": 0.36, "ring_miss": 0.17, "full_miss": 0.03},
    6: {"accuracy": 0.48, "neighbor_miss": 0.34, "ring_miss": 0.16, "full_miss": 0.02},
    7: {"accuracy": 0.52, "neighbor_miss": 0.32, "ring_miss": 0.14, "full_miss": 0.02},
    # BB
    8: {"accuracy": 0.56, "neighbor_miss": 0.31, "ring_miss": 0.12, "full_miss": 0.01},
    9: {"accuracy": 0.60, "neighbor_miss": 0.30, "ring_miss": 0.09, "full_miss": 0.01},
    # A
    10: {"accuracy": 0.64, "neighbor_miss": 0.29, "ring_miss": 0.06, "full_miss": 0.01},
    11: {"accuracy": 0.68, "neighbor_miss": 0.27, "ring_miss": 0.04, "full_miss": 0.01},
    12: {"accuracy": 0.71, "neighbor_miss": 0.25, "ring_miss": 0.03, "full_miss": 0.01},
    # AA
    13: {"accuracy": 0.75, "neighbor_miss": 0.22, "ring_miss": 0.02, "full_miss": 0.01},
    14: {"accuracy": 0.79, "neighbor_miss": 0.19, "ring_miss": 0.01, "full_miss": 0.01},
    15: {"accuracy": 0.83, "neighbor_miss": 0.15, "ring_miss": 0.01, "full_miss": 0.01},
    # SA
    16: {"accuracy": 0.87, "neighbor_miss": 0.11, "ring_miss": 0.01, "full_miss": 0.01},
    17: {"accuracy": 0.90, "neighbor_miss": 0.08, "ring_miss": 0.01, "full_miss": 0.01},
    18: {"accuracy": 0.92, "neighbor_miss": 0.06, "ring_miss": 0.01, "full_miss": 0.01},
}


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
        except Exception:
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

        # AI throw pacing
        self.ai_min_throw_delay_frames = 180  # 3.0s at 60 FPS
        self.ai_max_throw_delay_frames = 240  # 4.0s at 60 FPS
        self.ai_pre_throw_delay_frames = 90  # "walk to throw line" delay
        self.ai_auto_continue_delay_frames = 90  # delay before AI "presses A"
        self.ai_next_throw_frame = 0
        self.ai_turn_started = False
        self.ai_turn_ready_frame = 0
        self.ai_auto_continue_frame = -1
        self.frame_count = 0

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

    def _build_score_sector_candidates(self) -> Dict[int, List[int]]:
        """Precompute sector indices that can produce each score."""
        mapping: Dict[int, List[int]] = {}
        for sector_index in range(len(self.dartboard.sectors)):
            score = self._sector_index_to_score(
                sector_index, self.game_state.game_mode.bull_option
            )
            if score <= 0:
                continue
            mapping.setdefault(score, []).append(sector_index)
        return mapping

    def _sector_index_to_score(self, sector_index: int, bull_option: str = "25/50") -> int:
        """Convert sector index into scored points."""
        if sector_index == 0:
            return 50
        if sector_index == 1:
            return 50 if bull_option == "50/50" else 25
        if sector_index < 2:
            return 0
        main_sector = (sector_index - 2) // 4
        part = (sector_index - 2) % 4
        base = self.dartboard.SCORES[main_sector]
        if part == 1:
            return base * 3
        if part == 3:
            return base * 2
        return base

    def _score_to_sector_index(self, score: int) -> Optional[int]:
        """Pick a random sector index that maps to a score."""
        bull_option = getattr(self.game_state.game_mode, "bull_option", "25/50")
        candidates: List[int] = []
        for sector_index in range(len(self.dartboard.sectors)):
            if self._sector_index_to_score(sector_index, bull_option) == score:
                candidates.append(sector_index)
        if not candidates:
            return None
        return random.choice(candidates)

    def _score_to_hit_xy(self, score: int) -> Optional[Tuple[int, int]]:
        """Pick an (x, y) hit position for a desired score."""
        sector_index = self._score_to_sector_index(score)
        if sector_index is None:
            return None
        sector_pixels = self.dartboard.sectors[sector_index]
        if not sector_pixels:
            return None
        return random.choice(sector_pixels)

    def _choose_ai_target_score(self, ai_level: int) -> int:
        """Choose intended score based on current x01 game state."""
        player = self.game_state.get_current_player_data()
        remaining = player.score
        darts_left = max(0, 3 - len(player.shots))
        game_mode = self.game_state.game_mode
        double_in = getattr(game_mode, "in_option", "single") == "double"
        double_out = getattr(game_mode, "out_option", "single") == "double"
        opened = getattr(player, "double_in_satisfied", False)

        # Double-in: focus on opening doubles until satisfied.
        if double_in and not opened:
            return random.choice([40, 32, 24, 20, 16])

        # Direct finishes on a double when possible.
        if double_out:
            if remaining == 50:
                return 50
            if 2 <= remaining <= 40 and remaining % 2 == 0:
                return remaining

        # High skill: use simple setup preferences to avoid leaving 1.
        if ai_level >= 12 and darts_left > 1:
            preferred = [60, 57, 54, 51, 50, 45, 40, 38, 36, 34, 32]
            for hit in preferred:
                leave = remaining - hit
                if leave < 2:
                    continue
                if double_out:
                    if leave == 50 or (2 <= leave <= 40 and leave % 2 == 0):
                        return hit
                    if leave == 1:
                        continue
                return hit

        # Mid skill: attempt practical checkouts and setup.
        if 7 <= ai_level <= 11:
            if remaining >= 61:
                return 60
            if remaining >= 41:
                return random.choice([45, 40, 38, 36])

        # Low skill: mostly score on 20 bed.
        if remaining > 60:
            return random.choice([60, 20, 20, 5, 1])
        return max(1, min(remaining, random.choice([20, 16, 12, 8, 4, remaining])))

    def _neighbor_score_same_ring(self, score: int) -> int:
        """Miss to neighboring segment while keeping ring multiplier."""
        if score in (25, 50):
            return 25 if score == 50 else random.choice([1, 5, 20])
        if score <= 0:
            return 0

        multiplier = 1
        if score % 3 == 0 and (score // 3) in self.dartboard.SCORES:
            multiplier = 3
            base = score // 3
        elif score % 2 == 0 and (score // 2) in self.dartboard.SCORES:
            multiplier = 2
            base = score // 2
        else:
            base = score

        if base not in self.dartboard.SCORES:
            return 0
        idx = self.dartboard.SCORES.index(base)
        neighbor_idx = (idx + random.choice([-1, 1])) % len(self.dartboard.SCORES)
        return self.dartboard.SCORES[neighbor_idx] * multiplier

    def _ring_miss_same_sector(self, score: int) -> int:
        """Miss ring in same sector (e.g., T20->20 or D20->20)."""
        if score == 50:
            return 25
        if score == 25:
            return random.choice([0, 50, 1, 5, 20])
        if score <= 0:
            return 0
        if score % 3 == 0 and (score // 3) in self.dartboard.SCORES:
            return score // 3
        if score % 2 == 0 and (score // 2) in self.dartboard.SCORES:
            return score // 2
        # Single ring misses often become no score or neighbors.
        return random.choice([0, self._neighbor_score_same_ring(score)])

    def _sample_ai_actual_score(self, intended_score: int, ai_level: int) -> int:
        """Sample realized score using rating profile."""
        profile = AI_RATING_PROFILES.get(ai_level, AI_RATING_PROFILES[1])
        roll = random.random()
        if roll < profile["accuracy"]:
            return intended_score
        roll -= profile["accuracy"]
        if roll < profile["neighbor_miss"]:
            return self._neighbor_score_same_ring(intended_score)
        roll -= profile["neighbor_miss"]
        if roll < profile["ring_miss"]:
            return self._ring_miss_same_sector(intended_score)
        return 0

    def _get_ai_hit_xy(self) -> Optional[Tuple[int, int]]:
        """Generate a virtual AI hit coordinate for current turn."""
        ai_level = max(1, min(18, int(getattr(self.game_state, "ai_level", 1))))
        intended = self._choose_ai_target_score(ai_level)
        actual = self._sample_ai_actual_score(intended, ai_level)
        if actual <= 0:
            # Out-of-bounds intentionally triggers miss + shake logic.
            return (-1, -1)
        hit_xy = self._score_to_hit_xy(actual)
        if hit_xy is None:
            return (-1, -1)
        return hit_xy

    def _reset_ai_pacing(self) -> None:
        """Reset per-turn AI timing state."""
        self.ai_next_throw_frame = self.frame_count + self._get_ai_throw_delay_frames()
        self.ai_turn_started = False
        self.ai_turn_ready_frame = 0
        self.ai_auto_continue_frame = -1

    def _get_ai_throw_delay_frames(self) -> int:
        """Return AI throw gap in frames, scaled by AI level (3s..4s)."""
        ai_level = max(1, min(18, int(getattr(self.game_state, "ai_level", 1))))
        # Higher level throws slightly faster: L1≈4.0s, L18≈3.0s.
        ratio = (ai_level - 1) / 17.0
        delay = self.ai_max_throw_delay_frames - (
            self.ai_max_throw_delay_frames - self.ai_min_throw_delay_frames
        ) * ratio
        return int(round(delay))

    def handle_ai_turn(self):
        """Generate AI throws for x01 when AI player is active."""
        if not self.game_state.is_ai_turn():
            self.ai_turn_started = False
            self.ai_auto_continue_frame = -1
            return
        current_player_data = self.game_state.get_current_player_data()
        if len(current_player_data.shots) >= 3:
            return
        if not self.ai_turn_started:
            self.ai_turn_started = True
            self.ai_turn_ready_frame = self.frame_count + self.ai_pre_throw_delay_frames
            self.ai_next_throw_frame = self.ai_turn_ready_frame
            return
        if self.frame_count < self.ai_turn_ready_frame:
            return
        if self.frame_count < self.ai_next_throw_frame:
            return
        ai_hit = self._get_ai_hit_xy()
        if ai_hit is None:
            return
        self._process_single_hit(ai_hit[0], ai_hit[1], dart_index=None)
        self.ai_next_throw_frame = self.frame_count + self._get_ai_throw_delay_frames()

    def _perform_player_continue_switch(self) -> None:
        """Perform the same actions as pressing A to continue/switch turn."""
        self._play_sfx("button")
        self.game_state.turn_effects.clear_all_effects()
        self.game_state.switch_player()
        self._reset_ai_pacing()
        self.dartboard.clear_highlight()
        self._update_scoreboard()

    def _handle_ai_auto_continue(self) -> bool:
        """Let AI auto-continue after a delay, as if pressing A."""
        if self.game_state.current_state != GameStateEnum.PLAYING:
            self.ai_auto_continue_frame = -1
            return False
        if not self.game_state.is_ai_turn():
            self.ai_auto_continue_frame = -1
            return False
        current_player_data = self.game_state.get_current_player_data()
        if len(current_player_data.shots) < 3:
            self.ai_auto_continue_frame = -1
            return False
        if self.ai_auto_continue_frame < 0:
            self.ai_auto_continue_frame = (
                self.frame_count + self.ai_auto_continue_delay_frames
            )
            return True
        if self.frame_count < self.ai_auto_continue_frame:
            return True
        self._perform_player_continue_switch()
        self.ai_auto_continue_frame = -1
        return True

    def handle_dart_hits(self):
        """Process dart hits and update game state"""
        # Completely ignore dart hits in startup state
        hits = engine.get_dart_hits()
        current_state = self.game_state.current_state

        if current_state != GameStateEnum.PLAYING:
            return
        # hits is now a list of tuples (dart_index, x, y)
        for dart_index, x, y in hits:
            keep_processing = self._process_single_hit(x, y, dart_index=dart_index)
            if not keep_processing:
                return

    def _process_single_hit(self, x: int, y: int, dart_index=None) -> bool:
        """Process one board hit. Returns False to stop handling this frame."""
        if self.game_state.current_state != GameStateEnum.PLAYING:
            return False

        if not (0 <= x < 128 and 0 <= y < 128):
            # Shake the board for out-of-bounds hits
            self.dartboard.trigger_shake()
            # Count as a thrown dart worth zero
            current_player_data = self.game_state.get_current_player_data()
            current_player_data.shots.append(0)
            self._play_sfx("miss")
            # Update scoreboard immediately
            self._update_scoreboard()
            return False

        score = self.dartboard.get_score(x, y, self.game_state.game_mode)

        if score <= 0:
            # Shake the board for hits outside the playable rings
            self.dartboard.trigger_shake()
            # Count as a thrown dart worth zero
            current_player_data = self.game_state.get_current_player_data()
            current_player_data.shots.append(0)
            self._play_sfx("miss")
            # Update scoreboard immediately
            self._update_scoreboard()
            return False

        # Highlight the sector that was hit (skip if treated as miss above)
        sector_index = self.dartboard.get_sector_index(x, y)
        if sector_index >= 0:
            self.dartboard.highlight_sector(sector_index)

        # Trigger retro effect when dart hits, centered on hit location
        self.dartboard.trigger_retro_effect(x, y)

        # Enforce Double-In per player.
        if isinstance(self.game_state.game_mode, StandardMode) and (
            getattr(self.game_state.game_mode, "in_option", "single") == "double"
        ):
            current_player_data = self.game_state.get_current_player_data()
            if not getattr(current_player_data, "double_in_satisfied", False):
                is_double_hit = (sector_index == 0) or (
                    sector_index >= 2 and ((sector_index - 2) % 4) == 3
                )
                if not is_double_hit:
                    current_player_data.shots.append(0)
                    self.dartboard.trigger_shake()
                    self._play_sfx("miss")
                    self._update_scoreboard()
                    return False
                current_player_data.double_in_satisfied = True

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

            # Bust conditions under double-out.
            if (
                would_new_score < 0
                or would_new_score == 1
                or (would_new_score == 0 and not is_double_hit)
            ):
                # Restore score based on configuration
                if self.game_state.bust_restore_to_start_of_turn:
                    current_player_data.score = turn_start_score
                else:
                    current_player_data.score = remaining_before

                # Record this busted dart as 0 points (counts as thrown)
                current_player_data.shots.append(0)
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
                self._play_sfx("bust")
                self._update_scoreboard()
                self._check_bust_auto_switch()
                return False

        # Process shot through state manager
        success, shot_sound = self.game_state.process_shot(score, x, y)
        if success:
            # Play shot-specific sound (e.g., bust sound)
            if shot_sound:
                self._play_sfx(shot_sound)
            self._play_sfx("hit")
            self._update_scoreboard()
            current_player = self.game_state.current_player
            current_color = (255, 0, 0) if current_player == 0 else (0, 128, 255)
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
                if self.big_hit_active:
                    delay_seconds = self.big_hit_timer / 60.0
                    sound_name = self.game_state._check_turn_end_effects(delay_seconds)
                else:
                    sound_name = self.game_state._check_turn_end_effects()
                if sound_name:
                    self._play_sfx(sound_name)

            # Check for bust effects and auto-switch after completion
            self._check_bust_auto_switch()
        return True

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

        # Handle startup state - A button starts the game, B button shows settings (x01 only)
        if self.game_state.current_state == GameStateEnum.STARTUP:
            if button_events.get("btn_a"):  # A button starts the game
                self._play_sfx("start")
                # Start background music if available
                if getattr(self.game_state, "bgm_enabled", True):
                    self._start_bgm()
                self.game_state.start_game()
                self._reset_ai_pacing()
                # Restore dartboard rendering after startup overlay
                self.dartboard.clear_highlight()
                self._update_scoreboard()
                return
            elif button_events.get("btn_b"):  # B button shows settings for x01 only
                if isinstance(self.game_state.game_mode, StandardMode):
                    self._play_sfx("button")
                    self.game_state.show_settings()
                else:
                    # Optional: play a soft beep to indicate no-op
                    self._play_sfx("button")
                return

        # Handle settings state - A button goes back, arrows navigate
        if self.game_state.current_state == GameStateEnum.SETTINGS:
            if button_events.get("btn_a"):  # A button goes back to startup
                self._play_sfx("button")
                self.game_state.back_to_startup()
                return
            elif button_events.get("btn_up"):  # Up arrow - navigate up in settings
                self._play_sfx("button")
                self.game_state.navigate_settings_up()
                return
            elif button_events.get("btn_down"):  # Down arrow - navigate down in settings
                self._play_sfx("button")
                self.game_state.navigate_settings_down()
                return
            elif button_events.get("btn_left"):  # Left arrow - previous value
                self._play_sfx("button")
                self.game_state.navigate_settings_left()
                # Apply BGM state immediately if changed
                if getattr(self.game_state, "bgm_enabled", True):
                    self._start_bgm()
                else:
                    self._stop_bgm()
                return
            elif button_events.get("btn_right"):  # Right arrow - next value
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
                self._play_sfx("button")
                # Clear any active turn effects before switching
                self.game_state.turn_effects.clear_all_effects()
                # Transition to player switch state (which will handle the actual player switching)
                self.game_state.change_state(GameStateEnum.PLAYER_SWITCH)
                self._reset_ai_pacing()
                # Clear any highlighted sector when switching players
                self.dartboard.clear_highlight()
                self._update_scoreboard()
                return

        # AI auto-continues after it finishes 3 darts, with a delay.
        if self._handle_ai_auto_continue():
            return

        if button_events.get("btn_a"):  # A button - switch player
            # Only allow player switching if current player has finished their turn (3 darts)
            self._perform_player_continue_switch()

        if button_events.get("btn_b"):  # B button - reset game
            self._play_sfx("button")
            self.reset_game()
            self._reset_ai_pacing()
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
        # Initial setup - only update scoreboard if not in startup state
        if self.game_state.current_state != GameStateEnum.STARTUP:
            self._update_scoreboard()
        self.update_frame_buffer()

        running = True
        while running:
            self.frame_count += 1

            running = self.handle_events()
            self.handle_dart_hits()
            self.handle_ai_turn()
            self.handle_buttons()

            # Check for bust effects and auto-switch after completion
            self._check_bust_auto_switch()

            self.clock.tick(self.FPS)
            self.update_frame_buffer()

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
                except Exception:
                    pass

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
        except Exception:
            pass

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
                    self.game_state.turn_effects.clear_all_effects()
                    # Clear any highlighted sector
                    self.dartboard.clear_highlight()
                    # Transition to bust continue state to show the continue prompt
                    self.game_state.change_state(GameStateEnum.BUST_CONTINUE)
                    self._update_scoreboard()
                    return
