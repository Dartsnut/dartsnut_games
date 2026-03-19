"""State manager for game state management and transitions."""

from states import (
    TitleState,
    SettingsState,
    RegisterState,
    CountDownState,
    QuestionState,
    ResultState,
    SummaryState,
)
from state_constants import (
    TITLE,
    SETTINGS,
    REGISTER,
    COUNT_DOWN,
    QUESTION,
    RESULT,
    SUMMARY,
)
from settings import Settings


class StateManager:
    """Manages game state and state-specific data."""

    def __init__(self, engine=None, sound_manager=None):
        """Initialize state manager to TITLE state."""
        self.engine = engine
        self.sound_manager = sound_manager

        # Initialize settings
        self.settings = Settings()

        # Create state instances
        self.states = {
            TITLE: TitleState(),
            SETTINGS: SettingsState(self.settings),
            REGISTER: RegisterState(engine, sound_manager),
            COUNT_DOWN: CountDownState(),
            QUESTION: QuestionState(sound_manager),
            RESULT: ResultState(),
            SUMMARY: SummaryState(),
        }
        self.current_state_name = TITLE
        self.current_state = self.states[TITLE]

        # Game tracking
        self.current_question = 0
        self.max_questions = self.settings.get_question_count()
        self.player_wins = {"p1": 0, "p2": 0, "p3": 0, "p4": 0}  # For multi-player modes
        self.total_time = 0.0  # For single player mode
        self.question_times = []  # Track all question times

        # Player colors (from registration)
        self.p1_color = None
        self.p2_color = None
        self.p3_color = None
        self.p4_color = None

        # Play title BGM on startup
        self._update_bgm(TITLE)

    def _update_bgm(self, state_name):
        """Update BGM based on current state."""
        if self.sound_manager:
            if state_name == TITLE:
                self.sound_manager.play_bgm("title")
            else:
                self.sound_manager.play_bgm("playing")

    def get_state(self):
        """Get current game state name.

        Returns:
            str: Current state name
        """
        return self.current_state_name

    def set_state(self, new_state_name):
        """Change to a new state.

        Args:
            new_state_name: New state name to transition to
        """
        if new_state_name in self.states:
            # Call on_exit for current state
            self.current_state.on_exit()

            # Reset game tracking when transitioning from TITLE to REGISTER/COUNT_DOWN
            if self.current_state_name == TITLE and new_state_name in [
                REGISTER,
                COUNT_DOWN,
            ]:
                self.current_question = 0
                self.max_questions = self.settings.get_question_count()
                # Initialize wins based on game mode
                game_mode = self.settings.get_game_mode()
                if game_mode == "single":
                    self.player_wins = {}
                elif game_mode == "two_player":
                    self.player_wins = {"p1": 0, "p2": 0}
                elif game_mode == "three_player":
                    self.player_wins = {"p1": 0, "p2": 0, "p3": 0}
                else:  # four_player
                    self.player_wins = {"p1": 0, "p2": 0, "p3": 0, "p4": 0}
                self.total_time = 0.0
                self.question_times = []

            # Update current state
            self.current_state_name = new_state_name
            self.current_state = self.states[new_state_name]

            # Update BGM based on new state
            self._update_bgm(new_state_name)

            # Call on_enter for new state
            self.current_state.on_enter()

    def update(self, button_events, dart_hits=None, active_darts=None, dt=None):
        """Update state-specific logic.

        Args:
            button_events: Dictionary of button release events
            dart_hits: List of tuples (dart_index, x, y) for new dart hits
            active_darts: List of tuples (dart_index, x, y) for all active darts
            dt: Delta time in seconds since last frame
        """
        self.current_state.update(button_events, dart_hits, active_darts, self, dt)

    def get_state_data(self):
        """Get state-specific data.

        Returns:
            dict: State-specific data dictionary
        """
        return self.current_state.get_data()

    def get_current_state(self):
        """Get current state instance.

        Returns:
            BaseState: Current state instance
        """
        return self.current_state

    def get_settings(self):
        """Get settings instance.

        Returns:
            Settings: Settings instance
        """
        return self.settings

    def get_current_question(self):
        """Get current question number (0-indexed).

        Returns:
            int: Current question number
        """
        return self.current_question

    def advance_question(self):
        """Advance to next question.

        Returns:
            bool: True if more questions remain, False if game complete
        """
        self.current_question += 1
        return self.current_question < self.max_questions

    def record_win(self, player):
        """Record a win for a player (multi-player mode).

        Args:
            player: Player identifier ("p1", "p2", "p3", or "p4")
        """
        if player in self.player_wins:
            self.player_wins[player] += 1

    def record_time(self, time_taken):
        """Record time for a question (single player mode).

        Args:
            time_taken: Time taken in seconds
        """
        self.total_time += time_taken
        self.question_times.append(time_taken)

    def get_player_wins(self):
        """Get win counts for all players.

        Returns:
            dict: Dictionary mapping player names to win counts
        """
        return self.player_wins.copy()

    def get_total_time(self):
        """Get total time (single player mode).

        Returns:
            float: Total time in seconds
        """
        return self.total_time

    def get_average_time(self):
        """Get average time per question (single player mode).

        Returns:
            float: Average time in seconds
        """
        if self.question_times:
            return self.total_time / len(self.question_times)
        return 0.0

    def set_player_colors(self, p1_color, p2_color, p3_color=None, p4_color=None):
        """Set player colors from registration.

        Args:
            p1_color: RGB tuple for player 1
            p2_color: RGB tuple for player 2
            p3_color: RGB tuple for player 3 (optional)
            p4_color: RGB tuple for player 4 (optional)
        """
        self.p1_color = p1_color
        self.p2_color = p2_color
        self.p3_color = p3_color
        self.p4_color = p4_color

    def get_player_colors(self):
        """Get player colors.

        Returns:
            tuple: (p1_color, p2_color, p3_color, p4_color) RGB tuples
        """
        return self.p1_color, self.p2_color, self.p3_color, self.p4_color

