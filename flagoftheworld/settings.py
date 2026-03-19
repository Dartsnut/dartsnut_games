"""Settings management for FlagOfTheWorld game."""


class Settings:
    """Manages game settings."""

    def __init__(self):
        """Initialize default settings."""
        # Question count: number of questions per game
        self.question_count = 20

        # Game mode: "single", "two_player", "three_player", or "four_player"
        self.game_mode = "two_player"

    def get_question_count(self):
        """Get number of questions per game."""
        return self.question_count

    def set_question_count(self, count):
        """Set number of questions (1-50)."""
        if 1 <= count <= 50:
            self.question_count = count

    def get_game_mode(self):
        """Get current game mode."""
        return self.game_mode

    def set_game_mode(self, mode):
        """Set game mode: 'single', 'two_player', 'three_player', or 'four_player'."""
        if mode in ["single", "two_player", "three_player", "four_player"]:
            self.game_mode = mode

