"""State renderer for rendering different game states."""

import math
import pygame


class StateRenderer:
    """Handles rendering for all game states."""

    def __init__(self, main_display, secondary_display, get_font_func):
        """Initialize the state renderer.
        
        Args:
            main_display: Main display surface (128x128)
            secondary_display: Secondary display surface (64x32)
            get_font_func: Function to get font by size
        """
        self.main_display = main_display
        self.secondary_display = secondary_display
        self.get_font = get_font_func

    def render_title(self, state_data):
        """Render title screen with breathing animation.
        
        Args:
            state_data: Dictionary containing state-specific data (breath_timer)
        """
        # Clear main display with dark background
        self.main_display.fill((20, 20, 40))

        # Render game title text centered
        title_font = self.get_font(16)
        title_text = title_font.render("cowboy rivals", True, (255, 255, 255))
        title_rect = title_text.get_rect(center=(64, 50))
        self.main_display.blit(title_text, title_rect)

        # Render "press a to continue" with breathing animation
        # Calculate alpha using sine wave (range 1-255)
        breath_timer = state_data.get("breath_timer", 0.0)
        alpha = int(128 + 127 * math.sin(breath_timer))
        alpha = max(1, min(255, alpha))  # Clamp to valid range
        
        prompt_font = self.get_font(6)
        prompt_text = prompt_font.render("press a to continue", True, (255, 255, 255))
        prompt_text.set_alpha(alpha)
        prompt_rect = prompt_text.get_rect(center=(64, 90))
        self.main_display.blit(prompt_text, prompt_rect)

    def render_register(self, state_data):
        """Render register state with split screen and progress bars.
        
        Args:
            state_data: Dictionary containing register state data
        """
        # Clear main display with dark background
        self.main_display.fill((20, 20, 40))
        
        # Draw vertical divider line at x=64
        pygame.draw.line(self.main_display, (100, 100, 100), (64, 0), (64, 128), 1)
        
        # Render progress bars for countdowns
        # P1 (left side, x 0-63)
        if state_data.get("p1_countdown_timer") is not None:
            countdown_timer = state_data["p1_countdown_timer"]
            countdown_color = state_data.get("p1_countdown_color", (255, 255, 255))
            # Progress bar grows from bottom to top as countdown progresses
            # When timer is 3.0 (just started), bar is 0. When timer is 0.0 (done), bar is full height
            progress = (3.0 - countdown_timer) / 3.0
            bar_height = int(progress * 128)
            if bar_height > 0:
                pygame.draw.rect(
                    self.main_display,
                    countdown_color,
                    (0, 128 - bar_height, 64, bar_height)
                )
        
        # P2 (right side, x 64-127)
        if state_data.get("p2_countdown_timer") is not None:
            countdown_timer = state_data["p2_countdown_timer"]
            countdown_color = state_data.get("p2_countdown_color", (255, 255, 255))
            # Progress bar grows from bottom to top as countdown progresses
            # When timer is 3.0 (just started), bar is 0. When timer is 0.0 (done), bar is full height
            progress = (3.0 - countdown_timer) / 3.0
            bar_height = int(progress * 128)
            if bar_height > 0:
                pygame.draw.rect(
                    self.main_display,
                    countdown_color,
                    (64, 128 - bar_height, 64, bar_height)
                )
        
        # Render "X" marks for ignored darts
        ignored_darts = state_data.get("ignored_darts", [])
        for x, y, rgb in ignored_darts:
            # Render "x" in the dart's color at the dart's position
            x_font = self.get_font(12)
            x_text = x_font.render("x", True, rgb)
            x_rect = x_text.get_rect(center=(x, y))
            self.main_display.blit(x_text, x_rect)
        
        # Render "vs" fade-in animation if both colors are locked
        vs_fade_timer = state_data.get("vs_fade_timer")
        if vs_fade_timer is not None:
            alpha = int(vs_fade_timer * 255)
            alpha = max(0, min(255, alpha))  # Clamp to valid range
            
            vs_font = self.get_font(20)
            vs_text = vs_font.render("vs", True, (255, 255, 255))
            vs_text.set_alpha(alpha)
            vs_rect = vs_text.get_rect(center=(64, 64))
            self.main_display.blit(vs_text, vs_rect)

    def render_count_down(self):
        """Render count down state (placeholder)."""
        self.main_display.fill((20, 20, 40))
        font = self.get_font(12)
        text = font.render("count down", True, (255, 255, 255))
        text_rect = text.get_rect(center=(64, 64))
        self.main_display.blit(text, text_rect)

    def render_draw(self):
        """Render draw state (placeholder)."""
        self.main_display.fill((20, 20, 40))
        font = self.get_font(12)
        text = font.render("draw", True, (255, 255, 255))
        text_rect = text.get_rect(center=(64, 64))
        self.main_display.blit(text, text_rect)

    def render_settle(self):
        """Render settle state (placeholder)."""
        self.main_display.fill((20, 20, 40))
        font = self.get_font(12)
        text = font.render("settle", True, (255, 255, 255))
        text_rect = text.get_rect(center=(64, 64))
        self.main_display.blit(text, text_rect)

    def render(self, state, state_data):
        """Render based on current state.
        
        Args:
            state: Current game state
            state_data: State-specific data dictionary
        """
        # Clear secondary display with darker background
        self.secondary_display.fill((10, 10, 20))

        # Render based on current state
        if state == "title":
            self.render_title(state_data)
        elif state == "register":
            self.render_register(state_data)
        elif state == "count_down":
            self.render_count_down()
        elif state == "draw":
            self.render_draw()
        elif state == "settle":
            self.render_settle()

