import os
import pygame


DIRNAME = os.path.dirname(os.path.abspath(__file__))


class Scoreboard:
    """Handles the scoreboard rendering and display"""

    def __init__(self, width=64, height=32):
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)

        # Load scoreboard images
        self.score_board_red = pygame.image.load(
            os.path.join(DIRNAME, "Scoreboard Player Red.png")
        ).convert()
        self.score_board_blue = pygame.image.load(
            os.path.join(DIRNAME, "Scoreboard Player Blue.png")
        ).convert()
        # Cricket mode scoreboard image
        self.score_board_cricket = pygame.image.load(
            os.path.join(DIRNAME, "Cricket Points.png")
        ).convert()

    def draw(self, player, player_scores, shots, game_mode, player_hits=None):
        """Draw the scoreboard with current game state"""
        self.surface.fill((0, 0, 0, 0))

        # Draw background based on game mode and current player
        if getattr(game_mode, "name", None) == "Cricket":
            self.surface.blit(self.score_board_cricket, (0, 0))
        else:
            if player == 0:
                self.surface.blit(self.score_board_red, (0, 0))
            else:
                self.surface.blit(self.score_board_blue, (0, 0))

        # Draw current player score
        font = _get_font(27)
        if game_mode.name == "Cricket" and player_hits:
            text_surface = font.render(
                str(player_scores[player]), False, (255, 255, 255)
            )
        else:
            text_surface = font.render(
                str(player_scores[player]), False, (255, 255, 255)
            )
        text_rect = text_surface.get_rect(center=(46, 10))
        self.surface.blit(text_surface, text_rect)

        # Draw opponent score
        font = _get_font(15)
        if game_mode.name == "Cricket" and player_hits:
            text_surface = font.render(
                str(player_scores[1 - player]), False, (255, 255, 255)
            )
        else:
            text_surface = font.render(
                str(player_scores[1 - player]), False, (255, 255, 255)
            )
        text_rect = text_surface.get_rect(center=(48, 27))
        self.surface.blit(text_surface, text_rect)

        # Draw shot scores
        for i, shot in enumerate(shots):
            font = _get_font(15)
            text_surface = font.render(str(shot), False, (255, 255, 255))
            if i == 0:
                text_rect = text_surface.get_rect(center=(16, 7))
            elif i == 1:
                text_rect = text_surface.get_rect(center=(16, 17))
            else:
                text_rect = text_surface.get_rect(center=(16, 27))
            self.surface.blit(text_surface, text_rect)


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
