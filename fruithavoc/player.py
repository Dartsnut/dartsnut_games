"""Player class for tracking player state."""


class Player:
    """Represents a player in the game."""

    def __init__(self, player_number, color_name, color_rgb):
        """Initialize a player.
        
        Args:
            player_number: Player number (1-4)
            color_name: Color name (red, yellow, green, blue)
            color_rgb: RGB tuple for the color
        """
        self.player_number = player_number
        self.color_name = color_name
        self.color_rgb = color_rgb
        self.score = 0  # Current level score
        self.level_wins = 0  # Number of levels won

    def reset_score(self):
        """Reset the current level score."""
        self.score = 0

    def add_points(self, points):
        """Add points to the current score.
        
        Args:
            points: Points to add (can be negative for penalties)
        """
        self.score += points
        # Ensure score doesn't go below 0
        if self.score < 0:
            self.score = 0
