import pygame
import math
import os
import time
from typing import Dict, Any
from game_state import GameStateEnum, TurnEffectType
from game_modes import StandardMode


def _get_font(size: int) -> pygame.font.Font:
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


class StateRenderer:
    """Handles rendering different game states"""

    def __init__(self, screen: pygame.Surface, dartboard_surface: pygame.Surface):
        # Main composited screen surface (128x160)
        self.screen = screen
        # Dartboard area surface (128x128) where startup should render
        self.dartboard_surface = dartboard_surface
        self.font = _get_font(14)
        self.title_font = _get_font(20)  # Larger font for title
        self.mode_font = _get_font(16)  # Medium font for mode

    def render_state(self, game_info: Dict[str, Any]) -> None:
        """Render the current game state"""
        current_state = game_info["current_state"]

        if current_state == GameStateEnum.STARTUP:
            self._render_startup(game_info)
        elif current_state == GameStateEnum.SETTINGS:
            self._render_settings(game_info)
        elif current_state == GameStateEnum.GAME_OVER:
            self._render_game_over(game_info)
        elif current_state == GameStateEnum.PLAYER_SWITCH:
            self._render_player_switch(game_info)
        elif current_state == GameStateEnum.BUST_CONTINUE:
            self._render_bust_continue(game_info)
        elif current_state == GameStateEnum.PAUSED:
            self._render_paused()
        elif current_state == GameStateEnum.PLAYING:
            self._render_playing_state(game_info)

        # Always render turn effects on top of everything else
        self._render_turn_effects(game_info)

    def _render_game_over(self, game_info: Dict[str, Any]) -> None:
        """Render a full-screen, looping, slick winner animation in the winner's color."""
        winner = game_info["winner"]
        if winner is None:
            return

        # Winner color: player 0 → red, player 1 → blue
        base_color = (255, 0, 0) if winner == 0 else (0, 128, 255)
        cx, cy = 64, 80  # center of the full 128x160 screen
        ticks = pygame.time.get_ticks()
        t = ticks / 1000.0

        # Full-screen effect layer
        effect = pygame.Surface((128, 160), pygame.SRCALPHA)

        # 1) Subtle tinted backdrop that pulses
        pulse = 0.35 + 0.25 * (0.5 + 0.5 * math.sin(t * 2.0))
        backdrop = (
            int(base_color[0] * pulse),
            int(base_color[1] * pulse),
            int(base_color[2] * pulse),
            100,
        )
        effect.fill(backdrop)

        # 2) Rotating starburst rays
        ray_count = 16
        ray_alpha = 70
        angle0 = (ticks * 0.12) * math.pi / 180.0  # degrees per ms → radians
        for i in range(ray_count):
            a = angle0 + (2 * math.pi * i / ray_count)
            # alternating brightness
            k = 0.6 if i % 2 == 0 else 1.0
            color = (
                int(base_color[0] * k),
                int(base_color[1] * k),
                int(base_color[2] * k),
                ray_alpha,
            )
            # draw a slender triangle ray
            r_outer = 120
            r_inner = 10
            width_angle = math.radians(5)
            pts = []
            for da, r in [
                (0, r_outer),
                (width_angle, r_inner),
                (-width_angle, r_inner),
            ]:
                x = cx + int(round(r * math.cos(a + da)))
                y = cy + int(round(r * math.sin(a + da)))
                pts.append((x, y))
            pygame.draw.polygon(effect, color, pts)

        # 3) Expanding pulse rings
        for j in range(4):
            phase = (t * 0.8 + j * 0.22) % 1.0
            radius = int(8 + phase * 140)
            alpha = max(0, int(160 * (1 - phase)))
            if alpha > 0:
                ring_color = (base_color[0], base_color[1], base_color[2], alpha)
                pygame.draw.circle(effect, ring_color, (cx, cy), radius, 2)

        # 4) Floating sparkles that loop
        sparkle_alpha = 180
        for n in range(20):
            # deterministic looping paths
            ang = (t * (0.6 + 0.1 * (n % 3)) + n * 0.17) * 2 * math.pi
            rad = 20 + (n % 7) * 8 + 6 * math.sin(t * 1.7 + n)
            sx = cx + int(rad * math.cos(ang))
            sy = cy + int(rad * math.sin(ang))
            col = (base_color[0], base_color[1], base_color[2], sparkle_alpha)
            pygame.draw.circle(effect, col, (sx, sy), 1)

        # 5) Winner text with shadow and slight scale pulse
        text = f"PLAYER {winner + 1} WINS!"
        scale = 1.0 + 0.05 * math.sin(t * 4.0)
        size = max(20, int(24 * scale))
        title_font = _get_font(size)
        shadow_font = _get_font(size)

        text_surf = title_font.render(text, False, (255, 255, 255))
        text_rect = text_surf.get_rect(center=(cx, cy))
        shadow_surf = shadow_font.render(text, False, (0, 0, 0))
        shadow_rect = shadow_surf.get_rect(center=(cx + 2, cy + 2))

        # Compose effect to screen, then text on top
        self.screen.blit(effect, (0, 0))
        self.screen.blit(shadow_surf, shadow_rect)
        self.screen.blit(text_surf, text_rect)

    def _render_player_switch(self, game_info: Dict[str, Any]) -> None:
        """Render player switch state"""
        current_player = game_info["current_player"]
        player_text = f"Player {current_player + 1}'s Turn"
        text_surface = self.font.render(player_text, False, (255, 255, 255))
        text_rect = text_surface.get_rect(center=(64, 64))

        # Draw semi-transparent overlay
        overlay = pygame.Surface((128, 128))
        overlay.set_alpha(64)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Draw player text
        self.screen.blit(text_surface, text_rect)

    def _render_startup(self, game_info: Dict[str, Any]) -> None:
        """Render startup state - retro style with title and game mode onto dartboard surface"""
        target = self.dartboard_surface

        # Create retro gradient background (dark to light)
        for y in range(128):
            intensity = int(40 + (y / 128) * 60)  # 40 to 100
            color = (intensity, 0, 0)
            pygame.draw.line(target, color, (0, y), (128, y))

        # Add retro scanlines effect
        for y in range(0, 128, 3):
            scanline_surface = pygame.Surface((128, 1), pygame.SRCALPHA)
            scanline_surface.fill((0, 0, 0, 30))  # Semi-transparent black
            target.blit(scanline_surface, (0, y))

        # Draw decorative border
        border_color = (255, 200, 0)  # Golden border
        pygame.draw.rect(target, border_color, (0, 0, 128, 128), 3)

        # Draw inner border
        pygame.draw.rect(target, (255, 150, 0), (3, 3, 122, 122), 1)

        # Get game mode name from game info
        game_mode = game_info.get("game_mode")
        if game_mode and hasattr(game_mode, "name"):
            mode_name = game_mode.name
        else:
            mode_name = "Unknown Mode"

        # Draw title "DARTSNUTS" with retro styling
        title_text = "DARTSNUTS"
        title_surface = self.title_font.render(
            title_text, False, (255, 255, 0)
        )  # Bright yellow
        title_rect = title_surface.get_rect(center=(64, 35))

        # Add title shadow for retro effect
        title_shadow = self.title_font.render(title_text, False, (100, 100, 0))
        title_shadow_rect = title_shadow.get_rect(center=(66, 37))
        target.blit(title_shadow, title_shadow_rect)
        target.blit(title_surface, title_rect)

        # Draw subtitle line
        subtitle_color = (255, 200, 0)
        pygame.draw.line(target, subtitle_color, (20, 50), (108, 50), 2)

        # Display game mode text with retro styling
        mode_text = mode_name.upper()
        mode_surface = self.mode_font.render(mode_text, False, (255, 255, 255))
        mode_rect = mode_surface.get_rect(center=(64, 70))

        # Add mode text shadow
        mode_shadow = self.mode_font.render(mode_text, False, (100, 100, 100))
        mode_shadow_rect = mode_shadow.get_rect(center=(66, 72))
        target.blit(mode_shadow, mode_shadow_rect)
        target.blit(mode_surface, mode_rect)

        # Draw decorative elements
        # Left corner decoration
        pygame.draw.circle(target, (255, 200, 0), (15, 15), 3)
        pygame.draw.circle(target, (255, 150, 0), (15, 15), 1)

        # Right corner decoration
        pygame.draw.circle(target, (255, 200, 0), (113, 15), 3)
        pygame.draw.circle(target, (255, 150, 0), (113, 15), 1)

        # Bottom corner decorations
        pygame.draw.circle(target, (255, 200, 0), (15, 113), 3)
        pygame.draw.circle(target, (255, 150, 0), (15, 113), 1)
        pygame.draw.circle(target, (255, 200, 0), (113, 113), 3)
        pygame.draw.circle(target, (255, 150, 0), (113, 113), 1)

        # Add instruction text
        instruction_text = "A to Start"
        instruction_surface = self.font.render(instruction_text, False, (200, 200, 200))
        instruction_rect = instruction_surface.get_rect(center=(64, 100))
        target.blit(instruction_surface, instruction_rect)

        # Add settings instruction only for x01 mode
        from game_modes import StandardMode  # local import to avoid cycles

        if isinstance(game_mode, StandardMode):
            settings_text = "B = Settings"
            settings_surface = self.font.render(settings_text, False, (180, 180, 180))
            settings_rect = settings_surface.get_rect(center=(64, 115))
            target.blit(settings_surface, settings_rect)

    def _render_settings(self, game_info: Dict[str, Any]) -> None:
        """Render settings state - retro style settings screen with navigation"""
        target = self.dartboard_surface

        # Create retro gradient background (dark blue to light blue)
        for y in range(128):
            intensity = int(20 + (y / 128) * 80)  # 20 to 100
            color = (0, 0, intensity)
            pygame.draw.line(target, color, (0, y), (128, y))

        # Add retro scanlines effect
        for y in range(0, 128, 3):
            scanline_surface = pygame.Surface((128, 1), pygame.SRCALPHA)
            scanline_surface.fill((0, 0, 0, 30))  # Semi-transparent black
            target.blit(scanline_surface, (0, y))

        # Draw decorative border
        border_color = (0, 200, 255)  # Cyan border
        pygame.draw.rect(target, border_color, (0, 0, 128, 128), 3)

        # Draw inner border
        pygame.draw.rect(target, (0, 150, 200), (3, 3, 122, 122), 1)

        # Get game mode and settings info
        game_mode = game_info.get("game_mode")
        current_state = game_info.get("current_state")

        # Draw title "SETTINGS" with retro styling
        title_text = "SETTINGS"
        title_surface = self.title_font.render(
            title_text, False, (0, 255, 255)
        )  # Bright cyan
        title_rect = title_surface.get_rect(center=(64, 15))

        # Add title shadow for retro effect
        title_shadow = self.title_font.render(title_text, False, (0, 100, 100))
        title_shadow_rect = title_shadow.get_rect(center=(66, 17))
        target.blit(title_shadow, title_shadow_rect)
        target.blit(title_surface, title_rect)

        # Draw subtitle line
        subtitle_color = (0, 200, 255)
        pygame.draw.line(target, subtitle_color, (20, 30), (108, 30), 2)

        # Check if we're in 501 mode and show specific settings
        if isinstance(game_mode, StandardMode):
            self._render_501_settings(target, game_mode, game_info)
        else:
            # Show basic settings for other modes
            self._render_basic_settings(target, game_mode)

        # No control hints displayed

    def _render_501_settings(self, target, game_mode, game_info):
        """Render 501-specific settings with navigation"""
        # Get navigation state from game_info
        game_state = game_info.get("game_state")
        if game_state:
            selected_option = getattr(game_state, "settings_selected_option", 0)
            selected_value = getattr(game_state, "settings_selected_value", 0)
        else:
            selected_option = 0
            selected_value = 0

        # Settings options for 501 mode
        # Extend with audio toggles (BGM/SFX)
        game_state = game_info.get("game_state")
        bgm_status = (
            "ON" if (game_state and getattr(game_state, "bgm_enabled", True)) else "OFF"
        )
        sfx_status = (
            "ON" if (game_state and getattr(game_state, "sfx_enabled", True)) else "OFF"
        )
        ai_level = getattr(game_state, "ai_level", 0) if game_state else 0
        ai_status = "OFF" if ai_level == 0 else str(ai_level)
        options = [
            ("Game", game_mode.available_variants, game_mode.game_variant),
            ("In", game_mode.available_in_options, game_mode.in_option),
            ("Out", game_mode.available_out_options, game_mode.out_option),
            ("Bull", game_mode.available_bull_options, game_mode.bull_option),
            ("BGM", ["ON", "OFF"], bgm_status),
            ("SFX", ["ON", "OFF"], sfx_status),
            ("AI", ["OFF"] + [str(i) for i in range(1, 19)], ai_status),
        ]

        # Draw each option
        for i, (option_name, values, current_value) in enumerate(options):
            y_pos = 34 + i * 12

            # Highlight selected option
            if i == selected_option:
                # Draw selection background aligned to row height
                pygame.draw.rect(target, (0, 100, 150), (10, y_pos, 108, 12), 0)
                pygame.draw.rect(target, (0, 200, 255), (10, y_pos, 108, 12), 1)
                text_color = (255, 255, 255)
            else:
                text_color = (200, 200, 200)

            # Draw option name
            option_text = f"{option_name}:"
            option_surface = self.font.render(option_text, False, text_color)
            option_rect = option_surface.get_rect()
            option_rect.left = 15
            option_rect.centery = y_pos + 5
            target.blit(option_surface, option_rect)

            # Draw current value
            value_text = str(current_value)
            value_surface = self.font.render(value_text, False, text_color)
            value_rect = value_surface.get_rect()
            value_rect.right = 110
            value_rect.centery = y_pos + 5
            target.blit(value_surface, value_rect)

            # Draw navigation arrows for selected option
            if i == selected_option:
                # Left arrow
                left_arrow = "<"
                left_surface = self.font.render(left_arrow, False, (255, 255, 0))
                left_rect = left_surface.get_rect()
                left_rect.right = value_rect.left - 5
                left_rect.centery = y_pos + 5
                target.blit(left_surface, left_rect)

                # Right arrow
                right_arrow = ">"
                right_surface = self.font.render(right_arrow, False, (255, 255, 0))
                right_rect = right_surface.get_rect()
                right_rect.left = value_rect.right + 5
                right_rect.centery = y_pos + 5
                target.blit(right_surface, right_rect)

    def _render_basic_settings(self, target, game_mode):
        """Render basic settings for non-501 modes"""
        if game_mode and hasattr(game_mode, "name"):
            mode_name = game_mode.name
        else:
            mode_name = "Unknown Mode"

        # Display current game mode
        mode_text = f"Mode: {mode_name.upper()}"
        mode_surface = self.mode_font.render(mode_text, False, (255, 255, 255))
        mode_rect = mode_surface.get_rect(center=(64, 50))
        target.blit(mode_surface, mode_rect)

        # Draw basic settings option
        option_text = "A = Back"
        option_surface = self.font.render(option_text, False, (200, 200, 200))
        option_rect = option_surface.get_rect(center=(64, 80))
        target.blit(option_surface, option_rect)

    def _render_playing_state(self, game_info: Dict[str, Any]) -> None:
        """Render playing state - show indicator when player has finished turn"""
        current_player = game_info["current_player"]
        current_player_data = game_info["players"][current_player]

        # Check if current player has finished their turn (3 darts)
        if len(current_player_data.shots) >= 3:
            # Show "Press A to Continue" message
            continue_text = "Press A to Continue"
            text_surface = self.font.render(
                continue_text, False, (255, 255, 0)
            )  # Yellow text
            text_rect = text_surface.get_rect(center=(64, 64))

            # Draw semi-transparent overlay
            overlay = pygame.Surface((128, 128))
            overlay.set_alpha(80)  # Less transparent than other overlays
            overlay.fill((0, 0, 0))
            self.screen.blit(overlay, (0, 0))

            # Draw continue text
            self.screen.blit(text_surface, text_rect)

    def _render_bust_continue(self, game_info: Dict[str, Any]) -> None:
        """Render bust continue state - show press A to continue message"""
        # Show "Press A to Continue" message
        continue_text = "Press A to Continue"
        text_surface = self.font.render(
            continue_text, False, (255, 255, 0)
        )  # Yellow text
        text_rect = text_surface.get_rect(center=(64, 64))

        # Draw semi-transparent overlay
        overlay = pygame.Surface((128, 128))
        overlay.set_alpha(80)  # Less transparent than other overlays
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Draw continue text
        self.screen.blit(text_surface, text_rect)

    def _render_paused(self) -> None:
        """Render paused state"""
        pause_text = "PAUSED"
        text_surface = self.font.render(pause_text, False, (255, 255, 255))
        text_rect = text_surface.get_rect(center=(64, 64))

        # Draw semi-transparent overlay
        overlay = pygame.Surface((128, 128))
        overlay.set_alpha(128)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Draw pause text
        self.screen.blit(text_surface, text_rect)

    def _render_turn_effects(self, game_info: Dict[str, Any]) -> None:
        """Render turn-end effects"""
        turn_effects = game_info.get("turn_effects")
        if not turn_effects:
            return

        current_time = time.time()
        turn_effects.update_effects(current_time)
        active_effects = turn_effects.get_active_effects()

        if not active_effects:
            return

        # Render each active effect
        for effect in active_effects:
            self._render_single_turn_effect(effect, current_time)

    def _render_single_turn_effect(self, effect, current_time: float) -> None:
        """Render a single turn effect with animation"""
        progress = effect.get_progress(current_time)

        # Create effect surface
        effect_surface = pygame.Surface((128, 128), pygame.SRCALPHA)

        # Different effects based on type
        if effect.effect_type == TurnEffectType.HAT_TRICK:
            self._render_hat_trick_effect(effect_surface, progress, effect.color)
        elif effect.effect_type == TurnEffectType.TON:
            self._render_ton_effect(effect_surface, progress, effect.color)
        elif effect.effect_type == TurnEffectType.HIGH_TON:
            self._render_high_ton_effect(effect_surface, progress, effect.color)
        elif effect.effect_type == TurnEffectType.LOW_TON:
            self._render_low_ton_effect(effect_surface, progress, effect.color)
        elif effect.effect_type == TurnEffectType.BUST:
            self._render_bust_effect(effect_surface, progress, effect.color)
        elif effect.effect_type == TurnEffectType.CLOSE_CALL:
            self._render_close_call_effect(effect_surface, progress, effect.color)
        elif effect.effect_type == TurnEffectType.PLAYER_READY:
            self._render_player_ready_effect(
                effect_surface, progress, effect.color, effect.message
            )
        else:
            # Default effect
            self._render_default_effect(
                effect_surface, progress, effect.color, effect.message
            )

        # Blit effect to screen
        self.screen.blit(effect_surface, (0, 0))

    def _render_hat_trick_effect(
        self, surface: pygame.Surface, progress: float, color: tuple
    ) -> None:
        """Render hat trick effect with golden sparkles covering the board"""
        # Solid golden background covering the entire board
        pulse = 0.5 + 0.5 * math.sin(progress * math.pi * 4)

        # Full board solid golden background
        glow_intensity = int(255 * pulse * (1 - progress * 0.3))  # Fade out over time
        glow_color = (
            min(255, color[0] * glow_intensity // 255),
            min(255, color[1] * glow_intensity // 255),
            min(255, color[2] * glow_intensity // 255),
        )
        pygame.draw.rect(surface, glow_color, (0, 0, 128, 128))

        # Multiple sparkle rings covering the board
        for ring in range(3):
            ring_radius = 20 + ring * 30 + 15 * math.sin(progress * math.pi * 2)
            for i in range(12):
                angle = (progress * 2 * math.pi + i * math.pi / 6) % (2 * math.pi)
                x = 64 + int(ring_radius * math.cos(angle))
                y = 64 + int(ring_radius * math.sin(angle))
                if 0 <= x < 128 and 0 <= y < 128:
                    sparkle_alpha = int(255 * (1 - progress) * (1 - ring * 0.3))
                    sparkle_color = (*color, sparkle_alpha)
                    pygame.draw.circle(surface, sparkle_color, (x, y), 3)

        # Additional corner sparkles
        corners = [(16, 16), (112, 16), (16, 112), (112, 112)]
        for corner_x, corner_y in corners:
            sparkle_alpha = int(200 * (1 - progress))
            sparkle_color = (*color, sparkle_alpha)
            pygame.draw.circle(surface, sparkle_color, (corner_x, corner_y), 2)

        # Text
        if progress < 0.8:
            text = "HAT TRICK!"
            text_surf = self.title_font.render(text, False, color)
            text_rect = text_surf.get_rect(center=(64, 64))
            surface.blit(text_surf, text_rect)

    def _render_ton_effect(
        self, surface: pygame.Surface, progress: float, color: tuple
    ) -> None:
        """Render ton effect with magenta celebration covering the board"""
        # Full board solid pulsing background
        pulse = 0.5 + 0.5 * math.sin(progress * math.pi * 6)
        bg_intensity = int(255 * pulse * (1 - progress * 0.2))  # Fade out over time
        bg_color = (
            min(255, color[0] * bg_intensity // 255),
            min(255, color[1] * bg_intensity // 255),
            min(255, color[2] * bg_intensity // 255),
        )
        pygame.draw.rect(surface, bg_color, (0, 0, 128, 128))

        # Multiple expanding rings covering the board
        for i in range(5):
            ring_progress = (progress + i * 0.2) % 1.0
            radius = int(10 + ring_progress * 80)
            alpha = int(120 * (1 - ring_progress))
            ring_color = (*color, alpha)
            pygame.draw.circle(surface, ring_color, (64, 64), radius, 2)

        # Corner burst effects
        corners = [(32, 32), (96, 32), (32, 96), (96, 96)]
        for corner_x, corner_y in corners:
            for i in range(3):
                ring_progress = (progress + i * 0.3) % 1.0
                radius = int(5 + ring_progress * 25)
                alpha = int(100 * (1 - ring_progress))
                ring_color = (*color, alpha)
                pygame.draw.circle(surface, ring_color, (corner_x, corner_y), radius, 1)

        # Text with bounce
        if progress < 0.7:
            bounce = math.sin(progress * math.pi * 6) * 5
            text = "TON!"
            text_surf = self.title_font.render(text, False, color)
            text_rect = text_surf.get_rect(center=(64, 64 + int(bounce)))
            surface.blit(text_surf, text_rect)

    def _render_high_ton_effect(
        self, surface: pygame.Surface, progress: float, color: tuple
    ) -> None:
        """Render high ton effect with green celebration covering the board"""
        # Full board solid subtle background
        pulse = 0.5 + 0.5 * math.sin(progress * math.pi * 4)
        bg_intensity = int(255 * pulse * (1 - progress * 0.15))  # Fade out over time
        bg_color = (
            min(255, color[0] * bg_intensity // 255),
            min(255, color[1] * bg_intensity // 255),
            min(255, color[2] * bg_intensity // 255),
        )
        pygame.draw.rect(surface, bg_color, (0, 0, 128, 128))

        # Multiple expanding rings covering the board
        for i in range(4):
            ring_progress = (progress + i * 0.25) % 1.0
            radius = int(15 + ring_progress * 60)
            alpha = int(100 * (1 - ring_progress))
            ring_color = (*color, alpha)
            pygame.draw.circle(surface, ring_color, (64, 64), radius, 2)

        # Edge effects
        edge_positions = [(64, 16), (64, 112), (16, 64), (112, 64)]
        for edge_x, edge_y in edge_positions:
            for i in range(2):
                ring_progress = (progress + i * 0.5) % 1.0
                radius = int(8 + ring_progress * 20)
                alpha = int(80 * (1 - ring_progress))
                ring_color = (*color, alpha)
                pygame.draw.circle(surface, ring_color, (edge_x, edge_y), radius, 1)

        # Text with bounce
        if progress < 0.7:
            bounce = math.sin(progress * math.pi * 4) * 3
            text = "HIGH TON!"
            text_surf = self.title_font.render(text, False, color)
            text_rect = text_surf.get_rect(center=(64, 64 + int(bounce)))
            surface.blit(text_surf, text_rect)

    def _render_low_ton_effect(
        self, surface: pygame.Surface, progress: float, color: tuple
    ) -> None:
        """Render low ton effect with orange celebration covering the board"""
        # Full board solid subtle background
        pulse = 0.5 + 0.5 * math.sin(progress * math.pi * 3)
        bg_intensity = int(255 * pulse * (1 - progress * 0.1))  # Fade out over time
        bg_color = (
            min(255, color[0] * bg_intensity // 255),
            min(255, color[1] * bg_intensity // 255),
            min(255, color[2] * bg_intensity // 255),
        )
        pygame.draw.rect(surface, bg_color, (0, 0, 128, 128))

        # Multiple expanding rings covering the board
        for i in range(3):
            ring_progress = (progress + i * 0.33) % 1.0
            radius = int(10 + ring_progress * 50)
            alpha = int(80 * (1 - ring_progress))
            ring_color = (*color, alpha)
            pygame.draw.circle(surface, ring_color, (64, 64), radius, 2)

        # Corner accent effects
        corners = [(24, 24), (104, 24), (24, 104), (104, 104)]
        for corner_x, corner_y in corners:
            ring_progress = progress % 1.0
            radius = int(5 + ring_progress * 15)
            alpha = int(60 * (1 - ring_progress))
            ring_color = (*color, alpha)
            pygame.draw.circle(surface, ring_color, (corner_x, corner_y), radius, 1)

        # Text
        if progress < 0.7:
            text = "LOW TON!"
            text_surf = self.title_font.render(text, False, color)
            text_rect = text_surf.get_rect(center=(64, 64))
            surface.blit(text_surf, text_rect)

    def _render_bust_effect(
        self, surface: pygame.Surface, progress: float, color: tuple
    ) -> None:
        """Render bust effect with red warning covering the board"""
        # Solid pulsing red background covering the entire board
        pulse = 0.5 + 0.5 * math.sin(progress * math.pi * 8)
        bg_intensity = int(255 * pulse * (1 - progress * 0.25))  # Fade out over time
        bg_color = (
            min(255, color[0] * bg_intensity // 255),
            min(255, color[1] * bg_intensity // 255),
            min(255, color[2] * bg_intensity // 255),
        )
        pygame.draw.rect(surface, bg_color, (0, 0, 128, 128))

        # Multiple pulsing rings covering the board
        for i in range(3):
            ring_progress = (progress + i * 0.3) % 1.0
            radius = int(20 + ring_progress * 60)
            ring_alpha = int(100 * pulse * (1 - ring_progress))
            ring_color = (*color, ring_alpha)
            pygame.draw.circle(surface, ring_color, (64, 64), radius, 3)

        # Corner warning effects
        corners = [(32, 32), (96, 32), (32, 96), (96, 96)]
        for corner_x, corner_y in corners:
            shake_x = int(math.sin(progress * math.pi * 15) * 2)
            shake_y = int(math.sin(progress * math.pi * 12) * 2)
            corner_alpha = int(120 * pulse * (1 - progress))
            corner_color = (*color, corner_alpha)
            pygame.draw.circle(
                surface, corner_color, (corner_x + shake_x, corner_y + shake_y), 8, 2
            )

        # Shaking text
        shake_x = int(math.sin(progress * math.pi * 20) * 3)
        if progress < 0.8:
            text = "BUST!"
            text_surf = self.title_font.render(text, False, color)
            text_rect = text_surf.get_rect(center=(64 + shake_x, 64))
            surface.blit(text_surf, text_rect)

    def _render_close_call_effect(
        self, surface: pygame.Surface, progress: float, color: tuple
    ) -> None:
        """Render close call effect with orange warning covering the board"""
        # Solid flashing background covering the entire board
        flash = int(255 * (0.5 + 0.5 * math.sin(progress * math.pi * 10)))
        bg_intensity = int(flash * (1 - progress * 0.2))  # Fade out over time
        bg_color = (
            min(255, color[0] * bg_intensity // 255),
            min(255, color[1] * bg_intensity // 255),
            min(255, color[2] * bg_intensity // 255),
        )
        pygame.draw.rect(surface, bg_color, (0, 0, 128, 128))

        # Inner flashing border
        inner_flash = int(180 * (0.5 + 0.5 * math.sin(progress * math.pi * 8)))
        inner_border_color = (
            min(255, color[0] * inner_flash // 255),
            min(255, color[1] * inner_flash // 255),
            min(255, color[2] * inner_flash // 255),
        )
        pygame.draw.rect(surface, inner_border_color, (8, 8, 112, 112), 2)

        # Corner warning indicators
        corners = [(16, 16), (112, 16), (16, 112), (112, 112)]
        for corner_x, corner_y in corners:
            corner_flash = int(
                150 * (0.5 + 0.5 * math.sin(progress * math.pi * 12 + corner_x * 0.1))
            )
            corner_color = (*color, corner_flash)
            pygame.draw.circle(surface, corner_color, (corner_x, corner_y), 6, 2)

        # Text
        if progress < 0.7:
            text = "Close Call!"
            text_surf = self.title_font.render(text, False, color)
            text_rect = text_surf.get_rect(center=(64, 64))
            surface.blit(text_surf, text_rect)

    def _render_player_ready_effect(
        self, surface: pygame.Surface, progress: float, color: tuple, message: str
    ) -> None:
        """Render player ready effect on the secondary display (scoreboard area)"""
        # Create a surface for the secondary display area (64x32)
        secondary_surface = pygame.Surface((64, 32), pygame.SRCALPHA)

        # Fill with player's color as background
        secondary_surface.fill(color)

        # Render "Player X" text
        player_text = (
            f"Player {message.split()[1]}"  # Extract player number from message
        )
        player_surface = self.font.render(player_text, False, (255, 255, 255))
        player_rect = player_surface.get_rect(center=(32, 12))
        secondary_surface.blit(player_surface, player_rect)

        # Render "Ready" text
        ready_text = "Ready"
        ready_surface = self.font.render(ready_text, False, (255, 255, 255))
        ready_rect = ready_surface.get_rect(center=(32, 24))
        secondary_surface.blit(ready_surface, ready_rect)

        # Blit to the secondary display area (scoreboard area at y=128)
        # Note: We're rendering to the main screen, not the effect surface
        self.screen.blit(secondary_surface, (0, 128))

    def _render_default_effect(
        self, surface: pygame.Surface, progress: float, color: tuple, message: str
    ) -> None:
        """Render default effect for any unhandled effect types"""
        # Simple fade-in/fade-out text
        alpha = int(255 * (1 - progress))
        text_color = (*color, alpha)

        if message and progress < 0.8:
            text_surf = self.font.render(message, False, text_color)
            text_rect = text_surf.get_rect(center=(64, 64))
            surface.blit(text_surf, text_rect)
