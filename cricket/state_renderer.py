import pygame
import math
import os
from typing import Dict, Any
from game_state import GameStateEnum
from game_modes import CricketMode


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
        self.font = _get_font(16)
        self.title_font = _get_font(24)  # Larger font for title
        self.mode_font = _get_font(18)  # Medium font for mode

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
        elif current_state == GameStateEnum.PAUSED:
            self._render_paused()
        elif current_state == GameStateEnum.PLAYING:
            self._render_playing_state(game_info)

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

        # Hint for settings access on title screen
        settings_hint = "B = SETTINGS"
        settings_surface = self.font.render(settings_hint, False, (180, 180, 180))
        settings_rect = settings_surface.get_rect(center=(64, 115))
        target.blit(settings_surface, settings_rect)

        # If a transient title message is active, draw it centered overlayed
        title_message = game_info.get("title_message")
        if title_message:
            msg_surface = self.mode_font.render(title_message, False, (255, 255, 0))
            msg_rect = msg_surface.get_rect(center=(64, 90))
            # subtle shadow
            msg_shadow = self.mode_font.render(title_message, False, (60, 60, 0))
            msg_shadow_rect = msg_shadow.get_rect(center=(66, 92))
            target.blit(msg_shadow, msg_shadow_rect)
            target.blit(msg_surface, msg_rect)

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

        # Cricket-only build: show basic settings only
        self._render_basic_settings(target, game_mode, game_info)

        # No control hints displayed

    def _render_basic_settings(self, target, game_mode, game_info):
        """Render 501-specific settings with navigation"""
        # Get navigation state from game_info
        game_state = game_info.get("game_state")
        if game_state:
            selected_option = getattr(game_state, "settings_selected_option", 0)
            selected_value = getattr(game_state, "settings_selected_value", 0)
        else:
            selected_option = 0
            selected_value = 0

        # Settings options for Cricket-only: audio toggles (BGM/SFX)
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
            ("BGM", ["ON", "OFF"], bgm_status),
            ("SFX", ["ON", "OFF"], sfx_status),
            ("AI", ["OFF"] + [str(i) for i in range(1, 19)], ai_status),
        ]

        # Draw each option
        for i, (option_name, values, current_value) in enumerate(options):
            y_pos = 40 + i * 13

            # Highlight selected option
            if i == selected_option:
                # Draw selection background aligned to row height (13px)
                pygame.draw.rect(target, (0, 100, 150), (10, y_pos, 108, 13), 0)
                pygame.draw.rect(target, (0, 200, 255), (10, y_pos, 108, 13), 1)
                text_color = (255, 255, 255)
            else:
                text_color = (200, 200, 200)

            # Draw option name
            option_text = f"{option_name}:"
            option_surface = self.font.render(option_text, False, text_color)
            option_rect = option_surface.get_rect()
            option_rect.left = 15
            option_rect.centery = y_pos + 6
            target.blit(option_surface, option_rect)

            # Draw current value
            value_text = str(current_value)
            value_surface = self.font.render(value_text, False, text_color)
            value_rect = value_surface.get_rect()
            value_rect.right = 110
            value_rect.centery = y_pos + 6
            target.blit(value_surface, value_rect)

            # Draw navigation arrows for selected option
            if i == selected_option:
                # Left arrow
                left_arrow = "<"
                left_surface = self.font.render(left_arrow, False, (255, 255, 0))
                left_rect = left_surface.get_rect()
                left_rect.right = value_rect.left - 5
                left_rect.centery = y_pos + 6
                target.blit(left_surface, left_rect)

                # Right arrow
                right_arrow = ">"
                right_surface = self.font.render(right_arrow, False, (255, 255, 0))
                right_rect = right_surface.get_rect()
                right_rect.left = value_rect.right + 5
                right_rect.centery = y_pos + 6
                target.blit(right_surface, right_rect)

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
