import pygame
import os
import math


class TitleScreen:
    """Title screen for Around the World game"""

    def __init__(self, width=128, height=160):
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height))

        # Screen layout: main 128x128, secondary 64x32 at bottom left
        self.main_width = 128
        self.main_height = 128
        self.secondary_width = 64
        self.secondary_height = 32  # 64x32 for the secondary area

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.RED = (255, 0, 0)
        self.GREEN = (0, 255, 0)
        self.BLUE = (0, 0, 255)
        self.YELLOW = (255, 255, 0)
        self.ORANGE = (255, 165, 0)
        self.GOLD = (255, 200, 0)
        self.DARK_GOLD = (255, 150, 0)

        # Game state
        self.num_players = 2
        self.current_screen = "title"  # "title" or "options"
        self.selected_option = 0  # For options screen

        # Load fonts (50% smaller)
        self.font = self._load_font(size=8)
        self.small_font = self._load_font(size=6)
        self.title_font = self._load_font(size=12)
        self.mode_font = self._load_font(size=9)

    def _load_font(self, size=16):
        """Load the PICO-8 font or fallback to default"""
        try:
            # Try to load PICO-8 font
            font_path = os.path.join(os.path.dirname(__file__), "PICO-8.ttf")
            if os.path.exists(font_path):
                return pygame.font.Font(font_path, size)
        except:
            pass

        # Fallback to default font
        return pygame.font.Font(None, size)

    def handle_input(self, event):
        """Handle input events for title screen navigation - exact Cricket behavior"""
        if event.type == pygame.KEYDOWN:
            if self.current_screen == "title":
                if event.key == pygame.K_a or event.key == pygame.K_RETURN:
                    return "start_game"
                elif event.key == pygame.K_b or event.key == pygame.K_ESCAPE:
                    return "options"
            elif self.current_screen == "options":
                # Exact Cricket navigation behavior
                if event.key == pygame.K_UP or event.key == pygame.K_w:
                    # Navigate up in settings menu
                    if self.selected_option > 0:
                        self.selected_option -= 1
                elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                    # Navigate down in settings menu (now has 3 options: 0..2)
                    if self.selected_option < 2:
                        self.selected_option += 1
                elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                    # Navigate left in settings menu (previous value)
                    if self.selected_option == 0:  # Player
                        self.num_players = max(1, self.num_players - 1)
                    elif self.selected_option == 1:  # BGM
                        self.bgm_enabled = not self.bgm_enabled
                    elif self.selected_option == 2:  # SFX
                        self.sfx_enabled = not self.sfx_enabled
                elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                    # Navigate right in settings menu (next value)
                    if self.selected_option == 0:  # Player
                        self.num_players = min(2, self.num_players + 1)
                    elif self.selected_option == 1:  # BGM
                        self.bgm_enabled = not self.bgm_enabled
                    elif self.selected_option == 2:  # SFX
                        self.sfx_enabled = not self.sfx_enabled
                elif event.key == pygame.K_b or event.key == pygame.K_ESCAPE:
                    # A button goes back to startup (exact Cricket behavior)
                    self.current_screen = "title"

        return None

    def draw(self, screen):
        """Draw the title screen"""
        if self.current_screen == "title":
            self._draw_title_screen(screen)
        elif self.current_screen == "options":
            self._draw_options_screen(screen)

    def _draw_title_screen(self, screen):
        """Draw the main title screen with retro styling on main 128x128 area"""
        # Clear the main area (128x128)
        main_area = pygame.Surface((self.main_width, self.main_height))

        # Create retro gradient background (dark to light) for main area
        for y in range(self.main_height):
            intensity = int(40 + (y / self.main_height) * 60)  # 40 to 100
            color = (intensity, 0, 0)
            pygame.draw.line(main_area, color, (0, y), (self.main_width, y))

        # Add retro scanlines effect
        for y in range(0, self.main_height, 3):
            scanline_surface = pygame.Surface((self.main_width, 1), pygame.SRCALPHA)
            scanline_surface.fill((0, 0, 0, 30))  # Semi-transparent black
            main_area.blit(scanline_surface, (0, y))

        # Draw decorative border for main area
        border_color = self.GOLD  # Golden border
        pygame.draw.rect(
            main_area, border_color, (0, 0, self.main_width, self.main_height), 3
        )

        # Draw inner border
        pygame.draw.rect(
            main_area,
            self.DARK_GOLD,
            (3, 3, self.main_width - 6, self.main_height - 6),
            1,
        )

        # Draw title "around the world" with retro styling
        title_text = "around the world"
        title_surface = self.title_font.render(title_text, False, self.YELLOW)
        title_rect = title_surface.get_rect(center=(self.main_width // 2, 35))

        # Add title shadow for retro effect
        title_shadow = self.title_font.render(title_text, False, (100, 100, 0))
        title_shadow_rect = title_shadow.get_rect(center=(self.main_width // 2 + 2, 37))
        main_area.blit(title_shadow, title_shadow_rect)
        main_area.blit(title_surface, title_rect)

        # Draw subtitle line
        subtitle_color = self.GOLD
        pygame.draw.line(
            main_area, subtitle_color, (20, 50), (self.main_width - 20, 50), 2
        )

        # Display game mode text with retro styling
        mode_text = "dart game"
        mode_surface = self.mode_font.render(mode_text, False, self.WHITE)
        mode_rect = mode_surface.get_rect(center=(self.main_width // 2, 70))

        # Add mode text shadow
        mode_shadow = self.mode_font.render(mode_text, False, (100, 100, 100))
        mode_shadow_rect = mode_shadow.get_rect(center=(self.main_width // 2 + 2, 72))
        main_area.blit(mode_shadow, mode_shadow_rect)
        main_area.blit(mode_surface, mode_rect)

        # Instructions
        start_text = self.font.render("a to start", False, (200, 200, 200))
        start_rect = start_text.get_rect(center=(self.main_width // 2, 100))
        main_area.blit(start_text, start_rect)

        # Hint for settings access on title screen
        settings_hint = "b = settings"
        settings_surface = self.font.render(settings_hint, False, (180, 180, 180))
        settings_rect = settings_surface.get_rect(center=(self.main_width // 2, 115))
        main_area.blit(settings_surface, settings_rect)

        # Draw decorative corner elements
        self._draw_decorative_corners(main_area)

        # Blit main area to screen
        screen.blit(main_area, (0, 0))

        # Draw secondary screen (32x32) at bottom left
        self._draw_secondary_screen(screen)

    def _draw_options_screen(self, screen):
        """Draw the options screen with exact Cricket game styling"""
        # Create main area surface (128x128)
        main_area = pygame.Surface((self.main_width, self.main_height))

        # Create retro gradient background (dark blue to light blue) - exact Cricket styling
        for y in range(self.main_height):
            intensity = int(20 + (y / self.main_height) * 80)  # 20 to 100
            color = (0, 0, intensity)
            pygame.draw.line(main_area, color, (0, y), (self.main_width, y))

        # Add retro scanlines effect
        for y in range(0, self.main_height, 3):
            scanline_surface = pygame.Surface((self.main_width, 1), pygame.SRCALPHA)
            scanline_surface.fill((0, 0, 0, 30))  # Semi-transparent black
            main_area.blit(scanline_surface, (0, y))

        # Draw decorative border - exact Cricket colors
        border_color = (0, 200, 255)  # Cyan border
        pygame.draw.rect(
            main_area, border_color, (0, 0, self.main_width, self.main_height), 3
        )

        # Draw inner border
        pygame.draw.rect(
            main_area,
            (0, 150, 200),
            (3, 3, self.main_width - 6, self.main_height - 6),
            1,
        )

        # Draw title "settings" with exact Cricket styling
        title_text = "settings"
        title_surface = self.title_font.render(
            title_text, False, (0, 255, 255)
        )  # Bright cyan
        title_rect = title_surface.get_rect(center=(self.main_width // 2, 15))

        # Add title shadow for retro effect
        title_shadow = self.title_font.render(title_text, False, (0, 100, 100))
        title_shadow_rect = title_shadow.get_rect(center=(self.main_width // 2 + 2, 17))
        main_area.blit(title_shadow, title_shadow_rect)
        main_area.blit(title_surface, title_rect)

        # Draw subtitle line
        subtitle_color = (0, 200, 255)
        pygame.draw.line(
            main_area, subtitle_color, (20, 30), (self.main_width - 20, 30), 2
        )

        # Render basic settings with exact Cricket navigation
        self._render_basic_settings(main_area)

        # Blit main area to screen
        screen.blit(main_area, (0, 0))

        # Draw secondary screen
        self._draw_secondary_screen(screen)

    def _render_basic_settings(self, target):
        """Render settings with exact Cricket game navigation"""
        # Settings options: Player count, BGM/SFX
        player_status = str(self.num_players)
        bgm_status = "on" if self.bgm_enabled else "off"
        sfx_status = "on" if self.sfx_enabled else "off"
        options = [
            ("player", ["1", "2"], player_status),
            ("bgm", ["on", "off"], bgm_status),
            ("sfx", ["on", "off"], sfx_status),
        ]

        # Draw each option with exact Cricket styling
        for i, (option_name, values, current_value) in enumerate(options):
            y_pos = 40 + i * 13

            # Highlight selected option - exact Cricket styling
            if i == self.selected_option:
                # Draw selection background aligned to row height (13px)
                pygame.draw.rect(
                    target, (0, 100, 150), (10, y_pos, self.main_width - 20, 13), 0
                )
                pygame.draw.rect(
                    target, (0, 200, 255), (10, y_pos, self.main_width - 20, 13), 1
                )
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
            value_rect.right = self.main_width - 18
            value_rect.centery = y_pos + 6
            target.blit(value_surface, value_rect)

            # Draw navigation arrows for selected option - exact Cricket styling
            if i == self.selected_option:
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

    def _draw_decorative_corners(self, screen):
        """Draw decorative corner elements like in Cricket game"""
        # Left corner decoration
        pygame.draw.circle(screen, self.GOLD, (15, 15), 3)
        pygame.draw.circle(screen, self.DARK_GOLD, (15, 15), 1)

        # Right corner decoration
        pygame.draw.circle(screen, self.GOLD, (self.width - 15, 15), 3)
        pygame.draw.circle(screen, self.DARK_GOLD, (self.width - 15, 15), 1)

        # Bottom corner decorations
        pygame.draw.circle(screen, self.GOLD, (15, self.height - 15), 3)
        pygame.draw.circle(screen, self.DARK_GOLD, (15, self.height - 15), 1)
        pygame.draw.circle(screen, self.GOLD, (self.width - 15, self.height - 15), 3)
        pygame.draw.circle(
            screen, self.DARK_GOLD, (self.width - 15, self.height - 15), 1
        )

    def _draw_secondary_screen(self, screen):
        """Draw the secondary screen (64x32) at bottom left for player info"""
        # Position: bottom left (0, 128) with size 64x32
        secondary_x = 0
        secondary_y = 128

        # Create secondary screen surface
        secondary_area = pygame.Surface((self.secondary_width, self.secondary_height))

        # Dark background for secondary area
        secondary_area.fill(self.BLACK)

        # Draw border for secondary area
        pygame.draw.rect(
            secondary_area,
            self.GOLD,
            (0, 0, self.secondary_width, self.secondary_height),
            2,
        )

        # Player count in secondary screen
        players_text = self.small_font.render(
            f"players: {self.num_players}", False, self.GREEN
        )
        players_rect = players_text.get_rect(center=(self.secondary_width // 2, 10))
        secondary_area.blit(players_text, players_rect)

        # Current screen indicator
        screen_text = "title" if self.current_screen == "title" else "options"
        screen_color = self.YELLOW if self.current_screen == "title" else self.BLUE
        screen_surface = self.small_font.render(screen_text, False, screen_color)
        screen_rect = screen_surface.get_rect(center=(self.secondary_width // 2, 22))
        secondary_area.blit(screen_surface, screen_rect)

        # Blit secondary area to main screen
        screen.blit(secondary_area, (secondary_x, secondary_y))

    def get_num_players(self):
        """Get the current number of players"""
        return self.num_players

    def set_screen(self, screen_name):
        """Set the current screen"""
        self.current_screen = screen_name
