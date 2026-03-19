import math
import pygame
import os


class Dartboard:
    """Handles the toy dartboard rendering and sector management"""

    def __init__(self, width=128, height=128):
        self.width = width
        self.height = height
        self.center = (width // 2, height // 2)
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.sectors = []
        self.scores = [[0 for _ in range(height)] for _ in range(width)]
        self.highlighted_sector = -1  # Track which sector is highlighted

        # Toy dartboard configuration
        self.radius_center = 8  # Center bull (200) - doubled from 4
        self.radius_inner_outer = (
            35  # Boundary between inner and outer ring - increased from 25
        )
        self.radius_outer_edge = 64  # Outer edge of dartboard (fills 128x128 surface)

        # Inner ring scores (12 sectors, 30° each, starting from top)
        # Scores: 140, 90, 150, 100, 160, 110, 170, 120, 180, 130, 190, 80
        self.INNER_SCORES = [110, 170, 120, 180, 130, 190, 80, 140, 90, 150, 100, 160]
        # Outer ring scores (12 sectors, 30° each)
        # Scores: 20, 10, 30, 10, 40, 10, 50, 10, 60, 10, 70, 10
        self.OUTER_SCORES = [10, 50, 10, 60, 10, 70, 10, 20, 10, 30, 10, 40]

        # Colors: Red, Yellow, Blue
        self.COLOR_RED = (200, 0, 0)
        self.COLOR_YELLOW = (255, 255, 0)
        self.COLOR_BLUE = (0, 100, 200)

        self._init_sectors()
        self._draw_labels()

    def _init_sectors(self):
        """Initialize toy dartboard sectors and scoring"""
        # Center bull (200 points, red)
        self.sectors.append([])
        for x in range(
            self.center[0] - self.radius_center,
            self.center[0] + self.radius_center + 1,
        ):
            for y in range(
                self.center[1] - self.radius_center,
                self.center[1] + self.radius_center + 1,
            ):
                distance = math.sqrt(
                    (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
                )
                if distance < self.radius_center:
                    self.sectors[0].append((x, y))
                    self.surface.set_at((x, y), self.COLOR_RED)
                    self.scores[x][y] = 200

        # Inner ring (12 sectors, 30° each)
        for i in range(12):
            # Each sector spans [i*30°, (i+1)*30°) with no overlap
            start_angle = math.radians(i * 30)
            end_angle = math.radians((i + 1) * 30)
            sector_pixels = []

            # Determine color: rotating pattern [blue, yellow, blue, red] repeating
            # Sector 1 (i=0, first inner ring sector) should be blue
            color_pattern = [
                self.COLOR_YELLOW,
                self.COLOR_BLUE,
                self.COLOR_RED,
                self.COLOR_BLUE,
            ]
            color = color_pattern[i % 4]

            # Collect pixels for this inner sector
            for x in range(
                self.center[0] - self.radius_inner_outer,
                self.center[0] + self.radius_inner_outer + 1,
            ):
                for y in range(
                    self.center[1] - self.radius_inner_outer,
                    self.center[1] + self.radius_inner_outer + 1,
                ):
                    distance = math.sqrt(
                        (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
                    )
                    if self.radius_center <= distance < self.radius_inner_outer:
                        angle = math.atan2(y - self.center[1], x - self.center[0])
                        # Normalize angle to [0, 2π)
                        if angle < 0:
                            angle += 2 * math.pi

                        # Check if angle is within sector (no wrap, no overlap)
                        if start_angle <= angle < end_angle:
                            sector_pixels.append((x, y))

            # Store sector and set colors/scores
            self.sectors.append(sector_pixels)
            for x, y in sector_pixels:
                self.surface.set_at((x, y), color)
                self.scores[x][y] = self.INNER_SCORES[i]

        # Outer ring (12 sectors, 30° each)
        for i in range(12):
            # Each sector spans [i*30°, (i+1)*30°) with no overlap
            start_angle = math.radians(i * 30)
            end_angle = math.radians((i + 1) * 30)
            sector_pixels = []

            # Determine color: rotating pattern [yellow, red, yellow, blue] repeating
            color_pattern = [
                self.COLOR_RED,
                self.COLOR_YELLOW,
                self.COLOR_BLUE,
                self.COLOR_YELLOW,
            ]
            color = color_pattern[i % 4]

            # Collect pixels for this outer sector
            for x in range(
                self.center[0] - self.radius_outer_edge,
                self.center[0] + self.radius_outer_edge + 1,
            ):
                for y in range(
                    self.center[1] - self.radius_outer_edge,
                    self.center[1] + self.radius_outer_edge + 1,
                ):
                    distance = math.sqrt(
                        (x - self.center[0]) ** 2 + (y - self.center[1]) ** 2
                    )
                    if self.radius_inner_outer <= distance < self.radius_outer_edge:
                        angle = math.atan2(y - self.center[1], x - self.center[0])
                        # Normalize angle to [0, 2π)
                        if angle < 0:
                            angle += 2 * math.pi

                        # Check if angle is within sector (no wrap, no overlap)
                        if start_angle <= angle < end_angle:
                            sector_pixels.append((x, y))

            # Store sector and set colors/scores
            self.sectors.append(sector_pixels)
            for x, y in sector_pixels:
                self.surface.set_at((x, y), color)
                self.scores[x][y] = self.OUTER_SCORES[i]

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

        # Redraw all sectors with highlight if needed
        for i, sector in enumerate(self.sectors):
            is_highlighted = i == self.highlighted_sector

            for x, y in sector:
                original_color = self._get_original_sector_color(i)

                if is_highlighted:
                    # Use transparent black overlay for good visibility on all colors
                    highlight_color = (0, 0, 0, 150)  # Transparent black with alpha
                    blended_color = self._blend_colors(original_color, highlight_color)
                    self.surface.set_at((x, y), blended_color)
                else:
                    # Use original color
                    self.surface.set_at((x, y), original_color)

        # Redraw labels on top
        self._draw_labels()

    def _draw_labels(self):
        """Draw score labels inside each sector"""
        # Load PICO-8 font
        font_path = None
        try:
            font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
        except Exception:
            pass

        if font_path and os.path.exists(font_path):
            font_small = pygame.font.Font(
                font_path, 5
            )  # Smaller font for center and inner ring
            font_outer = pygame.font.Font(font_path, 8)  # Font for outer ring
        else:
            font_small = pygame.font.Font(None, 6)
            font_outer = pygame.font.Font(None, 8)

        # Draw center label (200)
        center_text = font_small.render("200", False, (255, 255, 255))
        center_rect = center_text.get_rect(center=(self.center[0] + 1, self.center[1]))
        self.surface.blit(center_text, center_rect)

        # Draw inner ring labels
        for i in range(12):
            # Map label index to score index - rotate to match sector positions
            # Labels need to be rotated to align with sectors (offset by 3 positions, then +180° = 6 more positions)
            # Sector i=0 should show INNER_SCORES[3]=180, so rotate by +3, then add 180° (6 sectors) = +9 total
            score_index = (i - 3) % 12
            score = self.INNER_SCORES[score_index]
            # Calculate position at middle of inner ring (between center and inner_outer radius) + 5px outward
            mid_radius = (self.radius_center + self.radius_inner_outer) / 2 + 5
            # Angle at center of sector (sector i goes from i*30 to (i+1)*30, so center is at i*30 + 15)
            angle = math.radians(i * 30 + 15)
            x = int(self.center[0] + mid_radius * math.cos(angle - math.pi / 2)) + 1
            y = int(self.center[1] + mid_radius * math.sin(angle - math.pi / 2))

            # Determine label color: use black for yellow sectors, white for others
            # Inner ring pattern: [yellow, blue, red, blue] (i % 4)
            label_color = (200, 0, 0) if (i % 4 == 3) else (255, 255, 255)
            score_text = font_small.render(str(score), False, label_color)
            score_rect = score_text.get_rect(center=(x, y))
            self.surface.blit(score_text, score_rect)

        # Draw outer ring labels
        for i in range(12):
            # Map label index to score index - rotate to match sector positions
            # Labels need to be rotated to align with sectors (offset by 3 positions)
            # Sector i=0 should show OUTER_SCORES[3], so rotate by +3
            score_index = (i - 3) % 12
            score = self.OUTER_SCORES[score_index]
            # Calculate position at middle of outer ring (between inner_outer and outer_edge radius)
            mid_radius = (self.radius_inner_outer + self.radius_outer_edge) / 2
            # Angle at center of sector (sector i goes from i*30 to (i+1)*30, so center is at i*30 + 15)
            angle = math.radians(i * 30 + 15)
            x = int(self.center[0] + mid_radius * math.cos(angle - math.pi / 2))
            y = int(self.center[1] + mid_radius * math.sin(angle - math.pi / 2))

            # Determine label color: use black for yellow sectors, white for others
            # Outer ring pattern: [red, yellow, blue, yellow] (i % 4)
            label_color = (200, 0, 0) if (i % 4 == 2 or i % 4 == 0) else (255, 255, 255)
            score_text = font_outer.render(str(score), False, label_color)
            score_rect = score_text.get_rect(center=(x, y))
            self.surface.blit(score_text, score_rect)

    def _get_original_sector_color(self, sector_index):
        """Get the original color for a sector"""
        if sector_index == 0:  # Center bull
            return self.COLOR_RED
        elif 1 <= sector_index <= 12:  # Inner ring
            i = sector_index - 1  # Convert to 0-based index (sector 1 -> i=0)
            # Rotating pattern [yellow, blue, red, blue] repeating (matches initialization)
            color_pattern = [
                self.COLOR_YELLOW,
                self.COLOR_BLUE,
                self.COLOR_RED,
                self.COLOR_BLUE,
            ]
            return color_pattern[i % 4]
        else:  # Outer ring
            i = sector_index - 13
            # Rotating pattern [red, yellow, blue, yellow] repeating (matches initialization)
            color_pattern = [
                self.COLOR_RED,
                self.COLOR_YELLOW,
                self.COLOR_BLUE,
                self.COLOR_YELLOW,
            ]
            return color_pattern[i % 4]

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

    def get_score(self, x, y, game_mode=None):
        """Get the score for a given position"""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.scores[x][y]
        return 0

    def get_sector_index(self, x, y):
        """Get the sector index for a given position"""
        for i, sector in enumerate(self.sectors):
            if (x, y) in sector:
                return i
        return -1
