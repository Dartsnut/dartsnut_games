from enum import Enum
from typing import List, Optional, Dict, Any, cast
from dataclasses import dataclass
from game_modes import GameMode, CricketMode
from typing import TYPE_CHECKING, Optional


if TYPE_CHECKING:
    from game_modes import CricketMode as CricketModeType


class GameStateEnum(Enum):
    """Enumeration of all possible game states"""

    STARTUP = "startup"
    SETTINGS = "settings"
    MENU = "menu"
    PLAYING = "playing"
    PLAYER_SWITCH = "player_switch"
    GAME_OVER = "game_over"
    PAUSED = "paused"


@dataclass
class PlayerData:
    """Data structure for player information"""

    score: int
    hits: Dict[int, int]
    shots: List[int]
    # Placeholder for legacy x01 flag; not used in Cricket-only build
    double_in_satisfied: bool = False

    def __post_init__(self):
        pass


class GameState:
    """Main game state manager that handles all game logic and state transitions"""

    def __init__(self, initial_game_mode: Optional[GameMode] = None):
        # Core state
        self.current_state = GameStateEnum.STARTUP
        self.previous_state = None

        # Game data
        self.current_player = 0  # 0 = blue, 1 = red
        self.game_mode: GameMode = initial_game_mode or CricketMode()
        self.players: List[PlayerData] = []
        self.game_won = False
        self.winner: Optional[int] = None

        # No game-level double-in flag; tracked per-player in PlayerData

        # Audio settings (Cricket-only build): BGM and SFX toggles
        self.bgm_enabled: bool = True
        self.sfx_enabled: bool = True
        self.ai_level: int = 0
        self.ai_player_index: int = 1

        # Settings navigation
        self.settings_selected_option = (
            0  # 0 = game variant, 1 = in option, 2 = out option, 3 = bull option
        )
        self.settings_selected_value = 0  # Index within the selected option's values

        # Initialize players
        self._initialize_players()

    def _initialize_players(self):
        """Initialize player data based on current game mode"""
        initial_scores = self.game_mode.get_initial_scores()
        self.players = []

        for i in range(2):
            hits = (
                self.game_mode.get_initial_hits()
                if isinstance(self.game_mode, CricketMode)
                else {}
            )
            player_data = PlayerData(score=initial_scores[i], hits=hits, shots=[])

            self.players.append(player_data)

    def change_state(self, new_state: GameStateEnum) -> None:
        """Change the game state and handle any necessary transitions"""
        if new_state == self.current_state:
            print(f"[DEBUG] State change ignored - already in {new_state.value}")
            return

        print(f"[DEBUG] State change: {self.current_state.value} → {new_state.value}")
        self.previous_state = self.current_state
        self.current_state = new_state

        # Handle state-specific initialization
        if new_state == GameStateEnum.STARTUP:
            print(f"[DEBUG] Entering STARTUP state")
            self._on_enter_startup()
        elif new_state == GameStateEnum.SETTINGS:
            print(f"[DEBUG] Entering SETTINGS state")
            self._on_enter_settings()
        elif new_state == GameStateEnum.PLAYING:
            print(f"[DEBUG] Entering PLAYING state")
            self._on_enter_playing()
        elif new_state == GameStateEnum.GAME_OVER:
            print(f"[DEBUG] Entering GAME_OVER state")
            self._on_enter_game_over()
        elif new_state == GameStateEnum.PLAYER_SWITCH:
            print(f"[DEBUG] Entering PLAYER_SWITCH state")
            self._on_enter_player_switch()

    def _on_enter_startup(self) -> None:
        """Handle entering the startup state"""
        pass  # No special initialization needed

    def _on_enter_settings(self) -> None:
        """Handle entering the settings state"""
        # Initialize settings navigation
        self.settings_selected_option = 0
        self._update_settings_selected_value()

    def _on_enter_playing(self) -> None:
        """Handle entering the playing state"""
        pass  # No special initialization needed

    def _on_enter_game_over(self) -> None:
        """Handle entering the game over state"""
        self.game_won = True
        self.winner = self.current_player

    def _on_enter_player_switch(self) -> None:
        """Handle entering the player switch state"""
        # Clear current player's shots
        self.players[self.current_player].shots.clear()

        # Switch to next player
        self.current_player = 1 - self.current_player

        # Transition back to playing
        self.change_state(GameStateEnum.PLAYING)

    def process_shot(self, score: int, x: int, y: int) -> bool:
        """Process a dart shot and return True if the shot was valid"""
        print(
            f"[DEBUG] Processing shot: score={score}, pos=({x}, {y}), state={self.current_state.value}"
        )

        if self.current_state != GameStateEnum.PLAYING:
            print(f"[DEBUG] Shot ignored - not in PLAYING state")
            return False

        # Allow zero-score shots (misses) to count as a thrown dart
        if score < 0:
            print(f"[DEBUG] Shot ignored - invalid negative score {score}")
            return False

        # Check if player has already thrown 3 darts (both 501 and cricket modes)
        current_player = self.players[self.current_player]
        if len(current_player.shots) >= 3:
            print(
                f"[DEBUG] Shot ignored - player {self.current_player + 1} already threw 3 darts"
            )
            return False

        # Add shot to current player
        self.players[self.current_player].shots.append(score)
        print(f"[DEBUG] Shot added to player {self.current_player}")

        # Process shot (Cricket only)
        try:
            print(f"[DEBUG] Processing cricket shot")
            self._process_cricket_shot(score)

            # Check win condition
            if self._check_win_condition():
                print(f"[DEBUG] Win condition met - transitioning to GAME_OVER")
                self.change_state(GameStateEnum.GAME_OVER)
                return True

            # Check if player has finished their turn (3 darts)
            current_player = self.players[self.current_player]
            if len(current_player.shots) >= 3:
                print(
                    f"[DEBUG] Player {self.current_player + 1} finished turn (3 darts) - waiting for button A"
                )
                # Don't auto-switch, just return True to indicate shot was processed
                return True

            return True

        except Exception as e:
            print(f"[DEBUG] Error processing shot: {e}")
            return False

    def _process_cricket_shot(self, score: int) -> None:
        """Process a shot in cricket mode"""
        if not getattr(self.game_mode, "name", None) == "Cricket":
            return

        player = self.players[self.current_player]
        opponent = self.players[1 - self.current_player]

        # For type-checker: treat game_mode as CricketMode within this branch
        gm = cast("CricketModeType", self.game_mode)

        # Determine base number and marks based on score
        base_number = None
        marks = 0

        # Handle bullseye scoring (25 = outer bull = 1 mark, 50 = inner bull = 2 marks)
        if score == 25:  # Outer bull
            base_number = 25
            marks = 1
        elif score == 50:  # Inner bull
            base_number = 25
            marks = 2
        elif score in gm.cricket_targets:
            base_number = score
            marks = 1
        elif score in [t * 2 for t in gm.cricket_targets]:  # Doubles
            base_number = score // 2
            marks = 2
        elif score in [t * 3 for t in gm.cricket_targets]:  # Triples
            base_number = score // 3
            marks = 3

        if base_number is not None:
            # Add marks to the target and compute overflow for scoring
            prev_marks = player.hits.get(base_number, 0)
            new_total_marks = prev_marks + marks

            # Persist new marks
            player.hits[base_number] = new_total_marks

            print(
                f"[DEBUG] Cricket: {base_number} hit {marks} marks (total: {new_total_marks})"
            )

            # Points are awarded per excess mark beyond hits_needed achieved ON THIS DART,
            # provided the opponent has not closed this number.
            opponent_marks = opponent.hits.get(base_number, 0)
            if opponent_marks < gm.hits_needed:
                overflow_marks = 0
                if prev_marks >= gm.hits_needed:
                    # Already closed before this dart → all marks this dart are scoring marks
                    overflow_marks = marks
                else:
                    # Closed during this dart → only the portion beyond closure scores
                    overflow_marks = max(0, new_total_marks - gm.hits_needed)

                if overflow_marks > 0:
                    gained = base_number * overflow_marks
                    player.score += gained
                    print(
                        f"[DEBUG] Cricket: Scored {gained} pts from {overflow_marks} overflow mark(s) on {base_number} (total score: {player.score})"
                    )
                else:
                    remaining = max(0, gm.hits_needed - new_total_marks)
                    if remaining > 0:
                        print(
                            f"[DEBUG] Cricket: {base_number} needs {remaining} more mark(s) to close"
                        )
                    else:
                        print(
                            f"[DEBUG] Cricket: {base_number} just closed - points on next overflow marks"
                        )
            else:
                # Opponent already closed this number → no points, only track marks
                if new_total_marks <= gm.hits_needed:
                    remaining = max(0, gm.hits_needed - new_total_marks)
                    if remaining > 0:
                        print(
                            f"[DEBUG] Cricket: {base_number} needs {remaining} more mark(s) to close (opponent already closed)"
                        )
                    else:
                        print(
                            f"[DEBUG] Cricket: {base_number} closed but opponent closed too - no points"
                        )

            # Debug: print both players' hit maps in target order (20,19,18,17,16,15,25)
            try:
                order = [20, 19, 18, 17, 16, 15, 25]
                p0 = self.players[0].hits if len(self.players) > 0 else {}
                p1 = self.players[1].hits if len(self.players) > 1 else {}
                p0_str = " ".join([f"{t}:{p0.get(t, 0)}" for t in order])
                p1_str = " ".join([f"{t}:{p1.get(t, 0)}" for t in order])
                print(f"[DEBUG] Cricket Hits - P1 [{p0_str}] | P2 [{p1_str}]")
            except Exception:
                pass
        else:
            print(f"[DEBUG] Cricket: Score {score} is not a cricket target")

    def _check_win_condition(self) -> bool:
        """Check if the current player has won"""
        return self._check_cricket_win()

    def _check_cricket_win(self) -> bool:
        """Check win condition for cricket mode"""
        if not getattr(self.game_mode, "name", None) == "Cricket":
            return False

        current_player = self.players[self.current_player]
        opponent = self.players[1 - self.current_player]

        gm = cast("CricketModeType", self.game_mode)

        # Check if current player has closed all numbers
        all_closed = all(
            current_player.hits.get(target, 0) >= gm.hits_needed
            for target in gm.cricket_targets
        )

        print(f"[DEBUG] Cricket win check - Player {self.current_player + 1}:")
        print(f"[DEBUG]   Score: {current_player.score}")
        print(f"[DEBUG]   Hits: {current_player.hits}")
        print(f"[DEBUG]   All closed: {all_closed}")

        if all_closed:
            # Player has closed all numbers - check if they have equal or higher score
            print(
                f"[DEBUG]   Checking score: {current_player.score} >= {opponent.score}"
            )
            return current_player.score >= opponent.score

        return False

    def switch_game_mode(self) -> None:
        """Mode switching disabled; use CLI argument --mode to choose at startup."""
        print("[DEBUG] switch_game_mode called but disabled; use --mode at startup")

    def switch_game_mode_in_settings(self) -> None:
        """Mode switching in settings disabled; use CLI argument --mode to choose at startup."""
        print(
            "[DEBUG] switch_game_mode_in_settings called but disabled; use --mode at startup"
        )

    def reset_game(self) -> None:
        """Reset the game to initial state"""
        self.current_player = 0
        self.game_won = False
        self.winner = None
        self._initialize_players()
        self.change_state(GameStateEnum.STARTUP)

    def start_game(self) -> None:
        """Transition from startup to playing state"""
        if self.current_state == GameStateEnum.STARTUP:
            self.change_state(GameStateEnum.PLAYING)

    def show_settings(self) -> None:
        """Transition to settings state"""
        # Allow entering settings from startup regardless of game mode
        if self.current_state == GameStateEnum.STARTUP:
            self.change_state(GameStateEnum.SETTINGS)

    def back_to_startup(self) -> None:
        """Transition back to startup state from settings"""
        if self.current_state == GameStateEnum.SETTINGS:
            self.change_state(GameStateEnum.STARTUP)

    def navigate_settings_up(self) -> None:
        """Navigate up in settings menu"""
        if self.current_state == GameStateEnum.SETTINGS:
            if self.settings_selected_option > 0:
                self.settings_selected_option -= 1
                self._update_settings_selected_value()

    def navigate_settings_down(self) -> None:
        """Navigate down in settings menu"""
        if self.current_state == GameStateEnum.SETTINGS:
            # Cricket-only: BGM/SFX/AI (indices 0..2)
            if self.settings_selected_option < 2:
                self.settings_selected_option += 1
                self._update_settings_selected_value()

    def navigate_settings_left(self) -> None:
        """Navigate left in settings menu (previous value)"""
        if self.current_state == GameStateEnum.SETTINGS:
            # Cricket-only: toggle flags / cycle AI level
            if self.settings_selected_option == 0:
                self.bgm_enabled = not self.bgm_enabled
            elif self.settings_selected_option == 1:
                self.sfx_enabled = not self.sfx_enabled
            elif self.settings_selected_option == 2:
                self.ai_level = 18 if self.ai_level == 0 else self.ai_level - 1
            self._update_settings_selected_value()

    def navigate_settings_right(self) -> None:
        """Navigate right in settings menu (next value)"""
        if self.current_state == GameStateEnum.SETTINGS:
            # Cricket-only: toggle flags / cycle AI level
            if self.settings_selected_option == 0:
                self.bgm_enabled = not self.bgm_enabled
            elif self.settings_selected_option == 1:
                self.sfx_enabled = not self.sfx_enabled
            elif self.settings_selected_option == 2:
                self.ai_level = 0 if self.ai_level == 18 else self.ai_level + 1
            self._update_settings_selected_value()

    def _update_settings_selected_value(self) -> None:
        """Update selected value index for current Cricket settings row."""
        if self.settings_selected_option == 0:
            self.settings_selected_value = 0 if self.bgm_enabled else 1
        elif self.settings_selected_option == 1:
            self.settings_selected_value = 0 if self.sfx_enabled else 1
        elif self.settings_selected_option == 2:
            self.settings_selected_value = self.ai_level
        else:
            self.settings_selected_value = 0

    def _get_current_option_values(self) -> List:
        """Return values for current Cricket settings row."""
        if self.settings_selected_option in (0, 1):
            return ["ON", "OFF"]
        if self.settings_selected_option == 2:
            return ["OFF"] + [str(i) for i in range(1, 19)]
        return []

    def _apply_settings_change(self) -> None:
        """Cricket-only: no game-mode settings to apply"""
        return

    def is_ai_enabled(self) -> bool:
        """Return True when AI opponent is enabled."""
        return self.ai_level > 0

    def is_ai_turn(self) -> bool:
        """Return True when current turn should be played by AI."""
        return (
            self.current_state == GameStateEnum.PLAYING
            and self.is_ai_enabled()
            and self.current_player == self.ai_player_index
        )

    def switch_player(self) -> None:
        """Switch to the next player"""
        if self.current_state == GameStateEnum.PLAYING and not self.game_won:
            self.change_state(GameStateEnum.PLAYER_SWITCH)

    def get_current_player_data(self) -> PlayerData:
        """Get the current player's data"""
        return self.players[self.current_player]

    def get_opponent_data(self) -> PlayerData:
        """Get the opponent's data"""
        return self.players[1 - self.current_player]

    def get_game_info(self) -> Dict[str, Any]:
        """Get current game information for display"""
        return {
            "current_player": self.current_player,
            "game_mode": self.game_mode,
            "players": self.players,
            "game_won": self.game_won,
            "winner": self.winner,
            "current_state": self.current_state,
        }
