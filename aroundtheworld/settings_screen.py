import pygame
import os


class SettingsScreen:
    """Settings screen for Around the World game with exact Cricket game styling"""

    def __init__(self, width=128, height=160):
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height))

        # Screen layout: main 128x128, secondary 64x32 at bottom left
        self.main_width = 128
        self.main_height = 128
        self.secondary_width = 64
        self.secondary_height = 32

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

        # Settings state
        self.num_players = 2
        self.bgm_enabled = True
        self.sfx_enabled = True
        self.game_mode = "normal"  # normal, double, triple
        self.ai_level = 0  # 0=off, 1..18=enabled
        self.selected_option = 0  # 0=player, 1=bgm, 2=sfx, 3=game_mode, 4=ai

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
        except Exception:
            pass

        # Fallback to default font
        return pygame.font.Font(None, size)

    def handle_input(self, event):
        """Handle input events for settings navigation - exact Cricket behavior"""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP or event.key == pygame.K_w:
                # Navigate up in settings menu
                if self.selected_option > 0:
                    self.selected_option -= 1
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                # Navigate down in settings menu (now has 5 options: 0..4)
                if self.selected_option < 4:
                    self.selected_option += 1
            elif event.key == pygame.K_LEFT or event.key == pygame.K_a:
                # Navigate left in settings menu (previous value)
                if self.selected_option == 0:  # Player
                    self.num_players = max(1, self.num_players - 1)
                elif self.selected_option == 1:  # BGM
                    self.bgm_enabled = not self.bgm_enabled
                elif self.selected_option == 2:  # SFX
                    self.sfx_enabled = not self.sfx_enabled
                elif self.selected_option == 3:  # Game Mode
                    if self.game_mode == "normal":
                        self.game_mode = "triple"
                    elif self.game_mode == "double":
                        self.game_mode = "normal"
                    elif self.game_mode == "triple":
                        self.game_mode = "double"
                elif self.selected_option == 4:  # AI level
                    self.ai_level = max(0, self.ai_level - 1)
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_d:
                # Navigate right in settings menu (next value)
                if self.selected_option == 0:  # Player
                    self.num_players = min(4, self.num_players + 1)
                elif self.selected_option == 1:  # BGM
                    self.bgm_enabled = not self.bgm_enabled
                elif self.selected_option == 2:  # SFX
                    self.sfx_enabled = not self.sfx_enabled
                elif self.selected_option == 3:  # Game Mode
                    if self.game_mode == "normal":
                        self.game_mode = "double"
                    elif self.game_mode == "double":
                        self.game_mode = "triple"
                    elif self.game_mode == "triple":
                        self.game_mode = "normal"
                elif self.selected_option == 4:  # AI level
                    self.ai_level = min(18, self.ai_level + 1)
            elif event.key == pygame.K_b or event.key == pygame.K_ESCAPE:
                # B button goes back to title screen
                return "back_to_title"

        return None

    def draw(self, screen):
        """Draw the settings screen with exact Cricket game styling"""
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

        # Don't draw secondary screen for settings screen - keep it blank

    def _render_basic_settings(self, target):
        """Render settings with exact Cricket game navigation"""
        # Settings options: Player count, BGM/SFX, Game Mode, AI
        player_status = str(self.num_players)
        bgm_status = "on" if self.bgm_enabled else "off"
        sfx_status = "on" if self.sfx_enabled else "off"
        mode_status = self.game_mode
        ai_status = "off" if self.ai_level == 0 else str(self.ai_level)
        options = [
            ("player", ["1", "2", "3", "4"], player_status),
            ("bgm", ["on", "off"], bgm_status),
            ("sfx", ["on", "off"], sfx_status),
            ("mode", ["normal", "double", "triple"], mode_status),
            ("ai", ["off"] + [str(i) for i in range(1, 19)], ai_status),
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

    def _draw_secondary_screen(self, screen):
        """Draw the secondary screen (64x32) at bottom left for settings info"""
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
        screen_text = "settings"
        screen_color = self.BLUE
        screen_surface = self.small_font.render(screen_text, False, screen_color)
        screen_rect = screen_surface.get_rect(center=(self.secondary_width // 2, 22))
        secondary_area.blit(screen_surface, screen_rect)

        # Blit secondary area to main screen
        screen.blit(secondary_area, (secondary_x, secondary_y))

    def get_num_players(self):
        """Get the current number of players"""
        return self.num_players

    def get_bgm_enabled(self):
        """Get BGM setting"""
        return self.bgm_enabled

    def get_sfx_enabled(self):
        """Get SFX setting"""
        return self.sfx_enabled

    def get_game_mode(self):
        """Get game mode setting"""
        return self.game_mode

    def set_num_players(self, num_players):
        """Set the number of players"""
        self.num_players = num_players

    def set_bgm_enabled(self, enabled):
        """Set BGM setting"""
        self.bgm_enabled = enabled

    def set_sfx_enabled(self, enabled):
        """Set SFX setting"""
        self.sfx_enabled = enabled

    def set_game_mode(self, game_mode):
        """Set game mode setting"""
        self.game_mode = game_mode

    def get_ai_level(self):
        """Get AI level setting (0=off, 1..18=enabled)"""
        return self.ai_level

    def set_ai_level(self, level):
        """Set AI level setting (0=off, 1..18=enabled)"""
        self.ai_level = max(0, min(18, int(level)))
