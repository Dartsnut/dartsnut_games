import pygame
from constants import get_font
import random
import math


class Rectangle:
    def __init__(self, x, y, width, height, color=pygame.color.Color("white")):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.color = color
        self.rect = pygame.Rect(x, y, width, height)
        # Appearance animation state
        self._appear_duration_ms = 800
        self._appear_progress = 0.0
        self.is_disappearing = False
        self.disappearing_progress = 0.0
        self._disappear_duration_ms = 600
        self._disappear_start_ms = None

        # Sparkle effect properties
        self.sparkle_active = False
        self.sparkle_start_time = 0
        self.sparkle_duration = 1000  # 1 second
        self.sparkle_position = (0, 0)
        self.sparkle_color = pygame.color.Color("white")
        self.next_sparkle_time = random.randint(3000, 8000)  # 3-8 seconds
        self.sparkle_timer = 0

        # Wrong-hit animation properties
        self.wrong_hit_active = False
        self.wrong_hit_start_ms = 0
        self.wrong_hit_duration_ms = 700  # duration of the wrong-hit effect

    def update(self):
        # Update appear animation progress
        if not hasattr(self, "_appear_start_ms"):
            self._appear_start_ms = pygame.time.get_ticks()
        now = pygame.time.get_ticks()
        elapsed = max(0, now - self._appear_start_ms)
        duration = max(1, self._appear_duration_ms)
        t = min(1.0, elapsed / duration)
        # Ease-out cubic for a smooth finish
        self._appear_progress = 1.0 - pow(1.0 - t, 3)

        # Update disappearing animation progress
        if self.is_disappearing:
            if self._disappear_start_ms is None:
                self._disappear_start_ms = pygame.time.get_ticks()
            now = pygame.time.get_ticks()
            elapsed = max(0, now - self._disappear_start_ms)
            duration = max(1, self._disappear_duration_ms)
            t = min(1.0, elapsed / duration)
            # Ease-in cubic for a smooth start to disappearing
            self.disappearing_progress = pow(t, 3)

        # Update sparkle effect
        self._update_sparkle()

        # Update wrong-hit effect
        self._update_wrong_hit()

    def trigger_wrong_hit(self):
        """Trigger the wrong-hit animation effect for this rectangle."""
        self.wrong_hit_active = True
        self.wrong_hit_start_ms = pygame.time.get_ticks()

    def _update_sparkle(self):
        """Update sparkle effect timing and state"""
        now = pygame.time.get_ticks()

        if self.sparkle_active:
            # Check if sparkle should end
            if now - self.sparkle_start_time >= self.sparkle_duration:
                self.sparkle_active = False
                # Schedule next sparkle
                self.next_sparkle_time = random.randint(3000, 8000)
                self.sparkle_timer = now
        else:
            # Check if it's time for a new sparkle
            if now - self.sparkle_timer >= self.next_sparkle_time:
                self._start_sparkle()

    def _update_wrong_hit(self):
        """Advance wrong-hit animation timing and deactivate when complete."""
        if not self.wrong_hit_active:
            return
        now = pygame.time.get_ticks()
        elapsed = now - self.wrong_hit_start_ms
        if elapsed >= self.wrong_hit_duration_ms:
            self.wrong_hit_active = False

    def _start_sparkle(self):
        """Start a new sparkle effect"""
        self.sparkle_active = True
        self.sparkle_start_time = pygame.time.get_ticks()

        # Random position within the rectangle
        sparkle_x = random.randint(5, self.width - 5)
        sparkle_y = random.randint(5, self.height - 5)
        self.sparkle_position = (sparkle_x, sparkle_y)

        # Random sparkle color (bright variants of the rectangle color)
        r, g, b = self.color.r, self.color.g, self.color.b
        brightness = random.uniform(1.2, 1.8)  # 20-80% brighter
        self.sparkle_color = pygame.color.Color(
            min(255, int(r * brightness)),
            min(255, int(g * brightness)),
            min(255, int(b * brightness)),
        )

    def _draw_border(self, surface, rect, color, border_width=2):
        """Draw a 3D border effect around the rectangle"""
        r, g, b = color.r, color.g, color.b

        # Calculate border colors
        highlight_brightness = 1.3  # 30% brighter for highlights
        shadow_brightness = 0.7  # 30% darker for shadows

        highlight_color = (
            min(255, int(r * highlight_brightness)),
            min(255, int(g * highlight_brightness)),
            min(255, int(b * highlight_brightness)),
        )

        shadow_color = (
            max(0, int(r * shadow_brightness)),
            max(0, int(g * shadow_brightness)),
            max(0, int(b * shadow_brightness)),
        )

        # Draw top and left borders (highlights)
        pygame.draw.rect(
            surface,
            highlight_color,
            pygame.Rect(rect.x, rect.y, rect.width, border_width),
        )
        pygame.draw.rect(
            surface,
            highlight_color,
            pygame.Rect(rect.x, rect.y, border_width, rect.height),
        )

        # Draw bottom and right borders (shadows)
        pygame.draw.rect(
            surface,
            shadow_color,
            pygame.Rect(rect.x, rect.bottom - border_width, rect.width, border_width),
        )
        pygame.draw.rect(
            surface,
            shadow_color,
            pygame.Rect(rect.right - border_width, rect.y, border_width, rect.height),
        )

    def _draw_sparkle(self, surface, rect, scale=1.0):
        """Draw the sparkle effect"""
        if not self.sparkle_active:
            return

        now = pygame.time.get_ticks()
        elapsed = now - self.sparkle_start_time
        progress = elapsed / self.sparkle_duration

        # Sparkle animation: fade in, peak, fade out
        if progress < 0.3:  # Fade in
            alpha = int(255 * (progress / 0.3))
        elif progress < 0.7:  # Peak
            alpha = 255
        else:  # Fade out
            alpha = int(255 * ((1.0 - progress) / 0.3))

        # Calculate sparkle size (pulse effect)
        base_size = 3
        pulse = math.sin(progress * math.pi * 4) * 0.5 + 1.0  # Pulse 4 times
        sparkle_size = int(base_size * pulse * scale)

        # Draw sparkle as a cross pattern
        sparkle_x, sparkle_y = self.sparkle_position
        # Scale sparkle position for animations
        scaled_sparkle_x = sparkle_x * scale
        scaled_sparkle_y = sparkle_y * scale
        abs_x = rect.x + scaled_sparkle_x
        abs_y = rect.y + scaled_sparkle_y

        # Create sparkle surface with alpha
        sparkle_surface = pygame.Surface(
            (sparkle_size * 4, sparkle_size * 4), flags=pygame.SRCALPHA
        )

        # Draw cross pattern
        alpha = alpha if alpha >= 0 else 0
        sparkle_color_with_alpha = (*self.sparkle_color[:3], alpha)

        # Horizontal line
        pygame.draw.line(
            sparkle_surface,
            sparkle_color_with_alpha,
            (0, sparkle_size * 2),
            (sparkle_size * 4, sparkle_size * 2),
            max(1, int(2 * scale)),
        )
        # Vertical line
        pygame.draw.line(
            sparkle_surface,
            sparkle_color_with_alpha,
            (sparkle_size * 2, 0),
            (sparkle_size * 2, sparkle_size * 4),
            max(1, int(2 * scale)),
        )

        # Draw sparkle
        surface.blit(
            sparkle_surface, (abs_x - sparkle_size * 2, abs_y - sparkle_size * 2)
        )

    def draw(self, surface):
        # Ensure appear animation progresses even if update() isn't called every frame
        if not hasattr(self, "_appear_start_ms"):
            self._appear_start_ms = pygame.time.get_ticks()
        if self._appear_progress < 1.0:
            now = pygame.time.get_ticks()
            elapsed = max(0, now - self._appear_start_ms)
            duration = max(1, self._appear_duration_ms)
            t = min(1.0, elapsed / duration)
            self._appear_progress = 1.0 - pow(1.0 - t, 3)

        # If disappearing, don't draw
        if self.is_disappearing and self.disappearing_progress >= 1.0:
            return

        # If still appearing, draw scaled+faded version centered on final rect
        if self._appear_progress < 1.0:
            prog = max(0.0, min(1.0, self._appear_progress))
            # Start small and grow; small clamp avoids 0-size artifacts
            scale = max(0.15, prog)
            alpha = int(255 * prog)

            scaled_w = max(1, int(self.width * scale))
            scaled_h = max(1, int(self.height * scale))
            cx, cy = self.rect.center
            draw_x = int(cx - scaled_w / 2)
            draw_y = int(cy - scaled_h / 2)

            temp = pygame.Surface((scaled_w, scaled_h), flags=pygame.SRCALPHA)
            r, g, b = self.color.r, self.color.g, self.color.b
            pygame.draw.rect(
                temp, (r, g, b, alpha), pygame.Rect(0, 0, scaled_w, scaled_h)
            )
            surface.blit(temp, (draw_x, draw_y))

            # Draw scaled border and sparkle for appearing animation
            if (
                scaled_w > 4 and scaled_h > 4
            ):  # Only draw border if rectangle is big enough
                scaled_rect = pygame.Rect(draw_x, draw_y, scaled_w, scaled_h)
                self._draw_border(
                    surface, scaled_rect, self.color, max(1, int(2 * scale))
                )
                self._draw_sparkle(surface, scaled_rect, scale)
        else:
            # Apply disappearing animation if active
            if self.is_disappearing:
                # Shrink and fade out effect
                disappear_prog = max(0.0, min(1.0, self.disappearing_progress))
                scale = max(
                    0.1, 1.0 - disappear_prog * 0.8
                )  # Shrink to 20% of original size
                alpha = int(255 * (1.0 - disappear_prog))  # Fade to transparent

                scaled_w = max(1, int(self.width * scale))
                scaled_h = max(1, int(self.height * scale))
                cx, cy = self.rect.center
                draw_x = int(cx - scaled_w / 2)
                draw_y = int(cy - scaled_h / 2)

                temp = pygame.Surface((scaled_w, scaled_h), flags=pygame.SRCALPHA)
                r, g, b = self.color.r, self.color.g, self.color.b
                pygame.draw.rect(
                    temp, (r, g, b, alpha), pygame.Rect(0, 0, scaled_w, scaled_h)
                )
                surface.blit(temp, (draw_x, draw_y))

                # Draw scaled border and sparkle for disappearing animation
                if (
                    scaled_w > 4 and scaled_h > 4
                ):  # Only draw border if rectangle is big enough
                    scaled_rect = pygame.Rect(draw_x, draw_y, scaled_w, scaled_h)
                    self._draw_border(
                        surface, scaled_rect, self.color, max(1, int(2 * scale))
                    )
                    self._draw_sparkle(surface, scaled_rect, scale)
            else:
                pygame.draw.rect(surface, self.color, self.rect)

        # Draw index in center of rectangle
        if hasattr(self, "index"):
            # Calculate contrasting text color
            text_color = self.get_contrasting_color()

            # Calculate font size based on rectangle area (doubled)
            base_size = self.calculate_font_size() * 2
            if self._appear_progress < 1.0:
                # Scale text a bit with the rectangle while appearing
                font_size = max(12, int(base_size * max(0.5, self._appear_progress)))
            else:
                font_size = base_size
            font = get_font(font_size)

            # Render the index text
            text = font.render(str(self.index), False, text_color)

            # Apply alpha based on animation state
            if self._appear_progress < 1.0:
                text.set_alpha(int(255 * self._appear_progress))
            elif self.is_disappearing:
                disappear_prog = max(0.0, min(1.0, self.disappearing_progress))
                text.set_alpha(int(255 * (1.0 - disappear_prog)))

            text_rect = text.get_rect(center=self.rect.center)

            # Draw the text
            surface.blit(text, text_rect)

        # Draw border and sparkle for normal state
        if self._appear_progress >= 1.0 and not self.is_disappearing:
            self._draw_border(surface, self.rect, self.color)
            self._draw_sparkle(surface, self.rect, 1.0)

        # Draw wrong-hit overlay effect if active
        if self.wrong_hit_active:
            self._draw_wrong_hit_overlay(surface)

    def get_contrasting_color(self):
        """Calculate a contrasting text color based on background color"""
        # Get RGB values of the background color
        r, g, b = self.color.r, self.color.g, self.color.b

        # Calculate luminance (perceived brightness)
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255

        # Use white text for dark backgrounds, black text for light backgrounds
        if luminance > 0.5:
            return pygame.color.Color("black")
        else:
            return pygame.color.Color("white")

    def calculate_font_size(self):
        """Calculate appropriate font size based on rectangle area"""
        area = self.area()

        # Base font size on area with some constraints
        if area < 1000:  # Very small rectangles
            return 12
        elif area < 2500:  # Small rectangles
            return 16
        elif area < 5000:  # Medium rectangles
            return 20
        elif area < 10000:  # Large rectangles
            return 24
        else:  # Very large rectangles
            return 28

    def random_point(self):
        return (
            random.randint(self.width // 3, self.width * 2 // 3) + self.x,
            random.randint(self.height // 3, self.height * 2 // 3) + self.y,
        )

    def _draw_wrong_hit_overlay(self, surface):
        """Render an animated overlay inside the rectangle to indicate a wrong hit."""
        now = pygame.time.get_ticks()
        elapsed = max(0, now - self.wrong_hit_start_ms)
        duration = max(1, self.wrong_hit_duration_ms)
        t = min(1.0, elapsed / duration)  # 0..1

        # Local overlay surface
        overlay = pygame.Surface((self.width, self.height), flags=pygame.SRCALPHA)

        # Flashing background tint
        # Strong at start, easing out
        flash_alpha = int((1.0 - t) * 120)
        if flash_alpha > 0:
            overlay.fill((255, 60, 60, flash_alpha))

        # Animated 'X' with subtle glow
        # Thickness pulses at the beginning then fades
        pulse = max(0.0, math.sin((1.0 - t) * math.pi))  # 0..1
        base_thickness = 2 + int(2 * pulse)
        glow_layers = 2

        def draw_x(color_rgba, thickness):
            pygame.draw.line(
                overlay,
                color_rgba,
                (0, 0),
                (max(0, self.width - 1), max(0, self.height - 1)),
                thickness,
            )
            pygame.draw.line(
                overlay,
                color_rgba,
                (max(0, self.width - 1), 0),
                (0, max(0, self.height - 1)),
                thickness,
            )

        for i in range(glow_layers, -1, -1):
            alpha = int(200 * (1.0 - t) * (i + 1) / (glow_layers + 1))
            thickness = max(1, base_thickness + i * 2)
            draw_x((255, 100, 100, alpha), thickness)

        # Expanding ring from center for extra flair
        cx, cy = self.rect.center
        local_cx = self.width // 2
        local_cy = self.height // 2
        max_r = int(min(self.width, self.height) * 0.5)
        ring_r = int(max_r * t)
        if ring_r > 0:
            ring_alpha = int(180 * (1.0 - t))
            pygame.draw.circle(overlay, (255, 120, 120, ring_alpha), (local_cx, local_cy), ring_r, 2)

        # Blit overlay inside rect
        surface.blit(overlay, (self.rect.x, self.rect.y))

    def area(self):
        return self.width * self.height

    def set_index(self, index):
        self.index = index
