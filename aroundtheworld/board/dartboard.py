import math
import pygame
import os

TEXT_CORNER = [
    (80, -1),
    (97, 107),
    (62, 117),
    (111, 22),
    (43, -1),
    (121, 56),
    (26, 107),
    (4, 76),
    (12, 22),
    (118, 76),
    (123, 76),
    (0, 57),
    (4, 57),
    (21, 7),
    (26, 7),
    (118, 38),
    (123, 38),
    (0, 38),
    (5, 38),
    (111, 93),
    (116, 93),
    (8, 93),
    (13, 93),
    (77, 115),
    (82, 115),
    (96, 7),
    (101, 7),
    (41, 115),
    (46, 115),
    (59, -3),
    (65, -3),
]


class Dartboard:
    """Handles the dartboard rendering and sector management"""

    def __init__(self, width=128, height=128):
        self.width = width
        self.height = height
        self.center = (width // 2, height // 2)
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.animate_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.sectors = []
        self.scores = [[0 for _ in range(width)] for _ in range(height)]
        self.highlighted_sector = -1  # Track which sector is highlighted

        # Retro effect properties
        self.retro_effect_active = False
        self.retro_effect_timer = 0
        self.retro_effect_duration = 45  # frames (0.75 seconds at 60fps)
        self.retro_flash_intensity = 0
        self.retro_ripple_center = None
        self.retro_ripple_radius = 0

        # Shake effect properties (for out-of-board hits)
        self.shake_active = False
        self.shake_timer = 0
        self.shake_duration = 20  # frames (~0.33s at 60fps)
        self.shake_magnitude = 4  # max pixels of shake at start
        self._shake_offset = (0, 0)

        # One-shot rotary highlight effect (for valid hits)
        self.rotary_once_active = False
        self.rotary_once_color = (255, 0, 0)
        self.rotary_once_start_ms = 0
        self.rotary_once_duration_ms = 800  # ~0.8s → one full rotation (twice as fast)
        self.rotary_arc_span_rad = math.radians(28)

        # X animation for wrong hits
        self.x_animation_active = False
        self.x_animation_center = None
        self.x_animation_start_ms = 0
        self.x_animation_duration_ms = 1000  # 1 second
        self.x_animation_size = 0
        self.x_animation_max_size = 20

        # Dartboard configuration
        self.radius_double_bull = 3
        self.radius_single_bull = 7
        self.radius_inner_triple = 25
        self.radius_outer_triple = 31
        self.radius_inner_double = 50
        self.radius_outer_double = 56

        self.SCORES = [
            6,
            10,
            15,
            2,
            17,
            3,
            19,
            7,
            16,
            8,
            11,
            14,
            9,
            12,
            5,
            20,
            1,
            18,
            4,
            13,
        ]
        self.SECTOR_COLORS = [(150, 41, 3), (3, 124, 32), (247, 245, 119), (0, 0, 0)]

        self._init_sectors()

    def _init_sectors(self):
        """Initialize dartboard sectors and scoring"""
        # Draw sector numbers
        try:
            matched = pygame.font.match_font("PICO-8")
            print(f"Font path: {matched}")
        except Exception:
            matched = None
        if matched:
            font = pygame.font.Font(matched, 6)
            print(f"Font path: {font}")
        else:
            font_path = None
            try:
                font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
                print(f"Font path: {font_path}")
            except Exception:
                pass
            if font_path and os.path.exists(font_path):
                font = pygame.font.Font(font_path, 8)
                print(f"Font path: {font}")
            else:
                font = pygame.font.Font(None, 8)
                print(f"Font path: {font}")
        # expose text positions for highlighting from animation manager
        self.text_positions = TEXT_CORNER

        # Double bull (50 points)
        self.sectors.append([])
        for x in range(
            self.center[0] - self.radius_double_bull,
            self.center[0] + self.radius_double_bull + 1,
        ):
            for y in range(
                self.center[1] - self.radius_double_bull,
                self.center[1] + self.radius_double_bull + 1,
            ):
                if (
                    math.sqrt((x - self.center[0]) ** 2 + (y - self.center[1]) ** 2)
                    < self.radius_double_bull
                ):
                    self.sectors[0].append((x, y))
                    self.surface.set_at((x, y), self.SECTOR_COLORS[0])
                    self.scores[x][y] = 50

        # Single bull (25 points)
        self.sectors.append([])
        for x in range(
            self.center[0] - self.radius_single_bull,
            self.center[0] + self.radius_single_bull + 1,
        ):
            for y in range(
                self.center[1] - self.radius_single_bull,
                self.center[1] + self.radius_single_bull + 1,
            ):
                distance = math.sqrt(
                    (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
                )
                if self.radius_double_bull <= distance < self.radius_single_bull:
                    self.sectors[1].append((x, y))
                    self.surface.set_at((x, y), self.SECTOR_COLORS[1])
                    self.scores[x][y] = 25

        # Main dartboard sectors (20 sectors, 18° each)
        for i in range(20):
            start_angle = math.radians(i * 18 - 9)
            end_angle = math.radians((i + 1) * 18 - 9)
            sector_pixels = []

            # Determine sector color
            color = (0, 0, 0)
            if (i // 4) % 2 == 0:
                color = self.SECTOR_COLORS[2] if i % 2 == 0 else self.SECTOR_COLORS[1]
            else:
                color = self.SECTOR_COLORS[0] if i % 2 == 1 else self.SECTOR_COLORS[3]

            # Collect pixels for this sector
            for x in range(
                self.center[0] - self.radius_outer_double,
                self.center[0] + self.radius_outer_double + 1,
            ):
                for y in range(
                    self.center[1] - self.radius_outer_double,
                    self.center[1] + self.radius_outer_double + 1,
                ):
                    distance = math.sqrt(
                        (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
                    )
                    if self.radius_single_bull <= distance < self.radius_outer_double:
                        angle = math.atan2(y - self.center[1], x - self.center[0])
                        if i == 0:
                            if start_angle <= angle < end_angle:
                                sector_pixels.append((x, y))
                        else:
                            if angle < 0:
                                angle += 2 * math.pi
                            if start_angle <= angle < end_angle:
                                sector_pixels.append((x, y))

            # Divide sector into 4 parts (inner single, triple, outer single, double)
            small_sectors = [[], [], [], []]
            for x, y in sector_pixels:
                distance = math.sqrt(
                    (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
                )

                if self.radius_single_bull <= distance < self.radius_inner_triple:
                    small_sectors[0].append((x, y))  # Inner single
                    self.scores[x][y] = self.SCORES[i]
                    color = (
                        self.SECTOR_COLORS[2] if i % 2 == 1 else self.SECTOR_COLORS[3]
                    )
                    self.surface.set_at((x, y), color)
                elif self.radius_inner_triple <= distance < self.radius_outer_triple:
                    small_sectors[1].append((x, y))  # Triple ring
                    self.scores[x][y] = self.SCORES[i] * 3
                    color = (
                        self.SECTOR_COLORS[0] if i % 2 == 1 else self.SECTOR_COLORS[1]
                    )
                    self.surface.set_at((x, y), color)
                elif self.radius_outer_triple <= distance < self.radius_inner_double:
                    small_sectors[2].append((x, y))  # Outer single
                    self.scores[x][y] = self.SCORES[i]
                    color = (
                        self.SECTOR_COLORS[2] if i % 2 == 1 else self.SECTOR_COLORS[3]
                    )
                    self.surface.set_at((x, y), color)
                elif self.radius_inner_double <= distance < self.radius_outer_double:
                    small_sectors[3].append((x, y))  # Double ring
                    self.scores[x][y] = self.SCORES[i] * 2
                    color = (
                        self.SECTOR_COLORS[0] if i % 2 == 1 else self.SECTOR_COLORS[1]
                    )
                    self.surface.set_at((x, y), color)

            # Add all small sectors to the main sectors list
            for small_sector in small_sectors:
                self.sectors.append(small_sector)

        # Draw sector numbers on the dartboard
        self._draw_sector_numbers()

    def highlight_sector(self, sector_index):
        """Highlight a specific sector with a bright overlay"""
        self.highlighted_sector = sector_index
        self._redraw_with_highlight()

    def clear_highlight(self):
        """Clear the current highlight"""
        self.highlighted_sector = -1
        self._redraw_with_highlight()

    def _redraw_with_highlight(self):
        """Redraw the dartboard with current highlight"""
        # Clear the surface
        self.surface.fill((0, 0, 0, 0))

        # Draw sector numbers first (behind the board)
        self._draw_sector_numbers()

        # Redraw all sectors (on top of text)
        for i, sector in enumerate(self.sectors):
            highlight_color = None
            if i == self.highlighted_sector:
                highlight_color = (255, 255, 0, 128)  # Bright yellow with alpha

            for x, y in sector:
                if highlight_color:
                    # Apply highlight overlay
                    original_color = self._get_original_sector_color(i)
                    blended_color = self._blend_colors(original_color, highlight_color)
                    self.surface.set_at((x, y), blended_color)
                else:
                    # Use original color
                    self.surface.set_at((x, y), self._get_original_sector_color(i))

    def _get_original_sector_color(self, sector_index):
        """Get the original color for a sector"""
        if sector_index == 0:  # Double bull
            return self.SECTOR_COLORS[0]
        elif sector_index == 1:  # Single bull
            return self.SECTOR_COLORS[1]
        else:
            # Main sectors (20 sectors, each with 4 parts)
            main_sector = (sector_index - 2) // 4
            part = (sector_index - 2) % 4

            # Determine color based on sector and part
            if (main_sector // 4) % 2 == 0:
                base_color = (
                    self.SECTOR_COLORS[2]
                    if main_sector % 2 == 0
                    else self.SECTOR_COLORS[1]
                )
            else:
                base_color = (
                    self.SECTOR_COLORS[0]
                    if main_sector % 2 == 1
                    else self.SECTOR_COLORS[3]
                )

            # Adjust color for different parts (triple/double rings)
            if part == 1 or part == 3:  # Triple or double ring
                if main_sector % 2 == 1:
                    return self.SECTOR_COLORS[0]
                else:
                    return self.SECTOR_COLORS[1]
            else:  # Single areas
                if main_sector % 2 == 1:
                    return self.SECTOR_COLORS[2]
                else:
                    return self.SECTOR_COLORS[3]

    def _blend_colors(self, color1, color2):
        """Blend two colors with alpha blending"""
        if len(color1) == 3:
            color1 = (*color1, 255)
        if len(color2) == 3:
            color2 = (*color2, 255)

        alpha = color2[3] / 255.0
        blended = []
        for i in range(3):
            blended.append(int(color1[i] * (1 - alpha) + color2[i] * alpha))

        return tuple(blended)

    def _draw_sector_numbers(self):
        """Draw sector numbers on the dartboard"""

        # Draw sector numbers
        try:
            matched = pygame.font.match_font("PICO-8")
        except Exception:
            matched = None
        if matched:
            font = pygame.font.Font(matched, 8)
        else:
            font_path = None
            try:
                font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
            except Exception:
                pass
            if font_path and os.path.exists(font_path):
                font = pygame.font.Font(font_path, 6)
            else:
                font = pygame.font.Font(None, 6)
        # expose text positions for highlighting from animation manager
        # shift all text positions down by 3 pixels (moved up by 2px)
        self.text_positions = [(x, y + 3) for (x, y) in TEXT_CORNER]
        for i in range(20):
            if i < 9:
                text_surface = font.render(
                    str(i + 1), False, (255, 255, 255), pygame.SRCALPHA
                )
                self.surface.blit(text_surface, self.text_positions[i])
            else:
                text_surface_tens = font.render(
                    str((i + 1) // 10), False, (255, 255, 255), pygame.SRCALPHA
                )
                self.surface.blit(text_surface_tens, self.text_positions[i * 2 - 9])
                text_surface_units = font.render(
                    str((i + 1) % 10), False, (255, 255, 255), pygame.SRCALPHA
                )
                self.surface.blit(text_surface_units, self.text_positions[i * 2 - 8])

    def get_score(self, x, y, game_mode=None):
        """Get the score for a given position"""
        if 0 <= x < self.width and 0 <= y < self.height:
            base_score = self.scores[x][y]

            # Check if this is a single bull hit and if bull option is 50/50
            if base_score == 25 and game_mode and hasattr(game_mode, "bull_option"):
                if game_mode.bull_option == "50/50":
                    return 50  # Single bull scores 50 instead of 25

            return base_score
        return 0

    def get_sector_index(self, x, y):
        """Get the sector index for a given position"""
        for i, sector in enumerate(self.sectors):
            if (x, y) in sector:
                return i
        return -1

    def clear_animation(self):
        """Clear the animation surface"""
        self.animate_surface.fill((0, 0, 0, 0))

    def trigger_retro_effect(self, x=None, y=None):
        """Trigger the retro style effect when a dart hits.

        If x and y are provided and within bounds, center the ripple on (x, y).
        Otherwise, default to the board center.
        """
        self.retro_effect_active = True
        self.retro_effect_timer = self.retro_effect_duration
        self.retro_flash_intensity = 255

        # Initialize ripple effect from the hit location (or center if invalid)
        if (
            isinstance(x, int)
            and isinstance(y, int)
            and 0 <= x < self.width
            and 0 <= y < self.height
        ):
            self.retro_ripple_center = (x, y)
        else:
            self.retro_ripple_center = (self.width // 2, self.height // 2)
        self.retro_ripple_radius = 0

    def update_retro_effect(self):
        """Update the retro effect animation"""
        if not self.retro_effect_active:
            return

        # Update flash intensity
        if self.retro_flash_intensity > 0:
            self.retro_flash_intensity = max(0, self.retro_flash_intensity - 10)

        # Update ripple effect
        if self.retro_ripple_center:
            self.retro_ripple_radius += 2

        # Update timer
        self.retro_effect_timer -= 1
        if self.retro_effect_timer <= 0:
            self.retro_effect_active = False
            self.retro_ripple_center = None
            self.retro_ripple_radius = 0

    def update_x_animation(self):
        """Update the X animation"""
        if not self.x_animation_active:
            return

        now = pygame.time.get_ticks()
        elapsed = now - self.x_animation_start_ms
        progress = elapsed / max(1, self.x_animation_duration_ms)

        if progress >= 1.0:
            self.x_animation_active = False
            return

        # Animate size with ease-out curve
        ease_progress = 1 - (1 - progress) ** 2
        self.x_animation_size = int(self.x_animation_max_size * ease_progress)

    def update_shake(self):
        """Update shake offset if shake is active."""
        if not self.shake_active:
            self._shake_offset = (0, 0)
            return

        # Decay amplitude over time
        remaining_ratio = self.shake_timer / max(1, self.shake_duration)
        amplitude = self.shake_magnitude * remaining_ratio

        # Oscillate offset; use timer as phase to avoid randomness
        phase = self.shake_timer
        offset_x = int(round(amplitude * math.sin(phase * 0.9)))
        offset_y = int(round(amplitude * math.cos(phase * 1.3)))
        self._shake_offset = (offset_x, offset_y)

        # Decrement timer and stop when done
        self.shake_timer -= 1
        if self.shake_timer <= 0:
            self.shake_active = False
            self._shake_offset = (0, 0)

    def trigger_shake(self, magnitude=None, duration=None):
        """Trigger a brief screen shake for out-of-board hits."""
        if magnitude is not None:
            self.shake_magnitude = magnitude
        if duration is not None:
            self.shake_duration = duration
        self.shake_active = True
        self.shake_timer = self.shake_duration
        self._shake_offset = (0, 0)

    def get_shake_offset(self):
        """Get the current shake offset as (x, y)."""
        return self._shake_offset

    def draw_retro_effect(self, target_surface, offset=(0, 0)):
        """Draw the retro effect overlay"""
        if not self.retro_effect_active:
            return

        # Create effect surface
        effect_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)

        # Flash effect
        if self.retro_flash_intensity > 0:
            flash_alpha = int(self.retro_flash_intensity * 0.3)  # Reduce intensity
            flash_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            flash_surface.fill((255, 255, 255, flash_alpha))
            effect_surface.blit(flash_surface, (0, 0))

        # Scanline effect
        scanline_alpha = int(
            50 * (self.retro_effect_timer / self.retro_effect_duration)
        )
        for y in range(0, self.height, 4):  # Every 4th line
            scanline_surface = pygame.Surface((self.width, 2), pygame.SRCALPHA)
            scanline_surface.fill((0, 0, 0, scanline_alpha))
            effect_surface.blit(scanline_surface, (0, y))

        # CRT distortion effect
        distortion_alpha = int(
            30 * (self.retro_effect_timer / self.retro_effect_duration)
        )
        for x in range(0, self.width, 2):
            x_shift = int(2 * math.sin(x * 0.1 + self.retro_effect_timer * 0.2))
            if 0 <= x + x_shift < self.width:
                line_surface = pygame.Surface((1, self.height), pygame.SRCALPHA)
                line_surface.fill((255, 255, 255, distortion_alpha))
                effect_surface.blit(line_surface, (x + x_shift, 0))

        # Ripple effect
        if self.retro_ripple_center and self.retro_ripple_radius < 100:
            ripple_alpha = int(100 * (1 - self.retro_ripple_radius / 100))
            ripple_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            pygame.draw.circle(
                ripple_surface,
                (255, 255, 255, ripple_alpha),
                self.retro_ripple_center,
                self.retro_ripple_radius,
                2,
            )
            effect_surface.blit(ripple_surface, (0, 0))

        # Apply effect to target surface (respect shake offset)
        try:
            ox, oy = int(offset[0]), int(offset[1])
        except (TypeError, ValueError, IndexError):
            ox, oy = 0, 0
        target_surface.blit(effect_surface, (ox, oy))

    def draw_rotary_highlight(
        self, target_surface: pygame.Surface, color, offset=(0, 0)
    ) -> None:
        """Draw a rotating wedge highlight over the board using the given RGB color.

        The highlight spins around the board and covers the scoring rings area.
        """
        try:
            ox, oy = int(offset[0]), int(offset[1])
        except (TypeError, ValueError, IndexError):
            ox, oy = 0, 0

        # Time-based rotation angle (radians), centered and starting at 12 o'clock
        ticks = pygame.time.get_ticks()
        center_angle = (ticks * 0.004) % (2 * math.pi)
        center_angle -= math.pi / 2  # 12 o'clock
        arc_span = math.radians(28)  # wedge width

        start_angle = center_angle - arc_span / 2
        end_angle = center_angle + arc_span / 2

        # Cover the whole board radius from center to outer double ring
        inner_radius = 0
        outer_radius = self.radius_outer_double

        # Build wedge polygon points
        segments = 36
        step = (end_angle - start_angle) / max(1, segments)

        points = []
        cx, cy = self.center

        # Outer edge from start to end
        for i in range(segments + 1):
            a = start_angle + i * step
            x = cx + int(round(outer_radius * math.cos(a)))
            y = cy + int(round(outer_radius * math.sin(a)))
            points.append((x + ox, y + oy))

        # Inner edge back from end to start
        for i in range(segments, -1, -1):
            a = start_angle + i * step
            x = cx + int(round(inner_radius * math.cos(a)))
            y = cy + int(round(inner_radius * math.sin(a)))
            points.append((x + ox, y + oy))

        # Draw to a transient surface for alpha blending
        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        rgba = (color[0], color[1], color[2], 120)
        pygame.draw.polygon(surf, rgba, [(px - ox, py - oy) for (px, py) in points])

        target_surface.blit(surf, (ox, oy))

    def trigger_rotary_once(self, color: tuple) -> None:
        """Start a one-rotation wedge highlight using the provided RGB color."""
        self.rotary_once_active = True
        self.rotary_once_color = color
        self.rotary_once_start_ms = pygame.time.get_ticks()

    def trigger_x_animation(self, x: int, y: int) -> None:
        """Start an X animation at the specified coordinates for wrong hits."""
        self.x_animation_active = True
        self.x_animation_center = (x, y)
        self.x_animation_start_ms = pygame.time.get_ticks()
        self.x_animation_size = 0

    def draw_rotary_once(self, target_surface: pygame.Surface, offset=(0, 0)) -> None:
        """Draw the one-shot rotary highlight if active.

        Automatically deactivates after a full rotation.
        """
        if not self.rotary_once_active:
            return

        try:
            ox, oy = int(offset[0]), int(offset[1])
        except (TypeError, ValueError, IndexError):
            ox, oy = 0, 0

        now = pygame.time.get_ticks()
        elapsed = now - self.rotary_once_start_ms
        progress = elapsed / max(1, self.rotary_once_duration_ms)
        if progress >= 1.0:
            self.rotary_once_active = False
            return

        # Centered rotation that starts at 12 o'clock
        center_angle = progress * 2 * math.pi
        center_angle -= math.pi / 2
        arc_span = self.rotary_arc_span_rad
        start_angle = center_angle - arc_span / 2
        end_angle = center_angle + arc_span / 2

        inner_radius = 0
        outer_radius = self.radius_outer_double

        segments = 36
        step = (end_angle - start_angle) / max(1, segments)

        points = []
        cx, cy = self.center
        for i in range(segments + 1):
            a = start_angle + i * step
            x = cx + int(round(outer_radius * math.cos(a)))
            y = cy + int(round(outer_radius * math.sin(a)))
            points.append((x + ox, y + oy))
        for i in range(segments, -1, -1):
            a = start_angle + i * step
            x = cx + int(round(inner_radius * math.cos(a)))
            y = cy + int(round(inner_radius * math.sin(a)))
            points.append((x + ox, y + oy))

        surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        rgba = (
            self.rotary_once_color[0],
            self.rotary_once_color[1],
            self.rotary_once_color[2],
            140,
        )
        pygame.draw.polygon(surf, rgba, [(px - ox, py - oy) for (px, py) in points])
        target_surface.blit(surf, (ox, oy))

    def draw_x_animation(self, target_surface: pygame.Surface, offset=(0, 0)) -> None:
        """Draw the X animation if active."""
        if not self.x_animation_active or not self.x_animation_center:
            return

        try:
            ox, oy = int(offset[0]), int(offset[1])
        except (TypeError, ValueError, IndexError):
            ox, oy = 0, 0

        cx, cy = self.x_animation_center

        # Calculate alpha based on animation progress
        now = pygame.time.get_ticks()
        elapsed = now - self.x_animation_start_ms
        progress = elapsed / max(1, self.x_animation_duration_ms)
        alpha = int(255 * (1 - progress))  # Fade out over time

        # Draw X with two diagonal lines
        line_width = max(2, int(3 * (1 - progress)))  # Thicker at start, thinner at end

        # Create surface for X
        x_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)

        # Draw the X
        half_size = self.x_animation_size // 2
        start_x1 = cx - half_size
        start_y1 = cy - half_size
        end_x1 = cx + half_size
        end_y1 = cy + half_size

        start_x2 = cx - half_size
        start_y2 = cy + half_size
        end_x2 = cx + half_size
        end_y2 = cy - half_size

        # Draw both diagonal lines of the X
        pygame.draw.line(
            x_surface,
            (255, 0, 0, alpha),
            (start_x1, start_y1),
            (end_x1, end_y1),
            line_width,
        )
        pygame.draw.line(
            x_surface,
            (255, 0, 0, alpha),
            (start_x2, start_y2),
            (end_x2, end_y2),
            line_width,
        )

        # Blit to target surface
        target_surface.blit(x_surface, (ox, oy))
