"""Settings management for MathDarts game."""


class Settings:
    """Manages game settings."""

    def __init__(self):
        """Initialize default settings."""
        # Digits: 1-3 digits for operands
        self.digits = 2

        # Operations: list of available operations
        self.available_operations = ["+", "-", "x", "÷"]
        self.selected_operations = ["+", "-", "x", "÷"]  # All selected by default

        # Question count: number of questions per game
        self.question_count = 20

        # Game mode: "single" or "two_player"
        self.game_mode = "two_player"

    def get_digits(self):
        """Get number of digits for operands."""
        return self.digits

    def set_digits(self, digits):
        """Set number of digits (1-3)."""
        if 1 <= digits <= 3:
            self.digits = digits

    def get_operations(self):
        """Get list of selected operations."""
        return self.selected_operations.copy()

    def set_operations(self, operations):
        """Set selected operations."""
        # Validate that all operations are available
        valid_ops = [op for op in operations if op in self.available_operations]
        if valid_ops:
            self.selected_operations = valid_ops

    def toggle_operation(self, operation):
        """Toggle an operation in the selected list."""
        if operation in self.selected_operations:
            self.selected_operations.remove(operation)
            # Ensure at least one operation is selected
            if not self.selected_operations:
                self.selected_operations = [self.available_operations[0]]
        else:
            if operation in self.available_operations:
                self.selected_operations.append(operation)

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
        """Set game mode: 'single' or 'two_player'."""
        if mode in ["single", "two_player"]:
            self.game_mode = mode
