import pygame
from constants import PLAYER_COLORS


class Player:
    font = None  # Class variable for the font

    def __init__(self, player_id):
        """Initialize a player"""
        self.player_id = player_id
        self.points = 0
        self.color = PLAYER_COLORS[player_id - 1]  # Player IDs are 1-based

    def add_points(self, points):
        """Add points to player's score"""
        self.points += points

    def render(self, screen, x, y):
        """Render player score"""
        # Initialize the font if pygame is ready
        if not Player.font:
            pygame.font.init()
            Player.font = pygame.font.SysFont("Arial", 12)

        # Define the background box dimensions
        box_width = 32
        box_height = 16

        # Create the background box
        box_rect = pygame.Rect(
            x - box_width // 2, y - box_height // 2, box_width, box_height
        )

        pygame.draw.rect(screen, self.color, box_rect)

        # Create score text
        score_text = f"{self.points}"

        # Render the text
        if self.player_id == 1:
            text_surface = Player.font.render(score_text, True, (255, 255, 255))
        else:
            text_surface = Player.font.render(score_text, True, (0, 0, 0))

        # Position the text
        text_rect = text_surface.get_rect(center=(x, y))

        # Draw the text
        screen.blit(text_surface, text_rect)
