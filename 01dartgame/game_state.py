from enum import Enum
from typing import List, Optional, Dict, Any, cast, Union, Tuple
from dataclasses import dataclass, field
from game_modes import GameMode, StandardMode, CricketMode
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
    BUST_CONTINUE = "bust_continue"
    GAME_OVER = "game_over"
    PAUSED = "paused"


class TurnEffectType(Enum):
    """Enumeration of different turn-end effects"""

    HAT_TRICK = "hat_trick"  # 3 bulls (3x25 or 3x50)
    TON = "ton"  # 180 points exactly
    HIGH_TON = "high_ton"  # 150-179 points
    LOW_TON = "low_ton"  # 100-149 points
    BUST = "bust"  # Player went bust
    CLOSE_CALL = "close_call"  # Almost won but didn't
    PLAYER_READY = "player_ready"  # Player ready message


@dataclass
class TurnEffectData:
    """Data structure for turn-end effect information"""

    effect_type: TurnEffectType
    player_id: int
    start_time: float  # Time when effect started
    duration: float = 1.0  # Duration in seconds (constant 1 second)
    message: str = ""  # Optional message to display
    color: tuple = (255, 255, 255)  # RGB color for the effect

    def is_active(self, current_time: float) -> bool:
        """Check if the effect is still active"""
        return current_time - self.start_time < self.duration

    def get_progress(self, current_time: float) -> float:
        """Get the progress of the effect (0.0 to 1.0)"""
        elapsed = current_time - self.start_time
        return min(elapsed / self.duration, 1.0)


@dataclass
class PlayerData:
    """Data structure for player information"""

    score: int
    hits: Dict[int, int]
    shots: List[int]
    # For Standard x01 with Double-In: whether this player has satisfied opening double
    double_in_satisfied: bool = False
    # Score at the start of the current turn (for bust reset functionality)
    turn_start_score: int = 0
    # Hits at the start of the current turn (for cricket mode reset functionality)
    turn_start_hits: Dict[int, int] = field(default_factory=dict)

    def __post_init__(self):
        pass


class TurnEffectsManager:
    """Manages turn-end effects and their lifecycle"""

    def __init__(self):
        self.active_effects: List[TurnEffectData] = []

    def add_effect(
        self,
        effect_type: TurnEffectType,
        player_id: int,
        start_time: float,
        message: str = "",
        color: tuple = (255, 255, 255),
        duration: float = 1.0,
    ) -> None:
        """Add a new turn effect"""
        effect = TurnEffectData(
            effect_type=effect_type,
            player_id=player_id,
            start_time=start_time,
            message=message,
            color=color,
            duration=duration,
        )
        self.active_effects.append(effect)
        print(
            f"[DEBUG] Added turn effect: {effect_type.value} for player {player_id + 1}"
        )

    def update_effects(self, current_time: float) -> None:
        """Update effects and remove expired ones"""
        self.active_effects = [
            effect for effect in self.active_effects if effect.is_active(current_time)
        ]

    def get_active_effects(self) -> List[TurnEffectData]:
        """Get all currently active effects"""
        return self.active_effects

    def clear_all_effects(self) -> None:
        """Clear all active effects"""
        self.active_effects.clear()
        print("[DEBUG] Cleared all turn effects")


class GameState:
    """Main game state manager that handles all game logic and state transitions"""

    def __init__(self, initial_game_mode: Optional[GameMode] = None):
        # Core state
        self.current_state = GameStateEnum.STARTUP
        self.previous_state = None

        # Game data
        self.current_player = 0  # 0 = blue, 1 = red
        self.game_mode: GameMode = initial_game_mode or StandardMode()
        self.players: List[PlayerData] = []
        self.game_won = False
        self.winner: Optional[int] = None

        # Turn effects management
        self.turn_effects = TurnEffectsManager()

        # No game-level double-in flag; tracked per-player in PlayerData

        # Settings navigation
        self.settings_selected_option = 0  # 0 = game variant, 1 = in option, 2 = out option, 3 = bull option, 4 = BGM, 5 = SFX
        self.settings_selected_value = 0  # Index within the selected option's values

        # BGM toggle state
        self.bgm_enabled = True  # BGM starts enabled by default
        # SFX toggle state
        self.sfx_enabled = True  # SFX starts enabled by default

        # Bust behavior configuration
        # True: busted player's score goes back to start of turn
        # False: busted player's score goes back to before the busting dart (current behavior)
        self.bust_restore_to_start_of_turn = True

        # Initialize players
        self._initialize_players()

    def _initialize_players(self):
        """Initialize player data based on current game mode"""
        initial_scores = self.game_mode.get_initial_scores()
        self.players = []

        for i in range(2):
            if isinstance(self.game_mode, CricketMode):
                hits = self.game_mode.get_initial_hits()
                player_data = PlayerData(score=initial_scores[i], hits=hits, shots=[])
            else:
                player_data = PlayerData(score=initial_scores[i], hits={}, shots=[])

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
        elif new_state == GameStateEnum.BUST_CONTINUE:
            print(f"[DEBUG] Entering BUST_CONTINUE state")
            self._on_enter_bust_continue()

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
        # Set the turn start score and hits for the current player
        current_player = self.players[self.current_player]
        current_player.turn_start_score = current_player.score
        # For cricket mode, also track hits at turn start
        current_player.turn_start_hits = current_player.hits.copy()
        print(
            f"[DEBUG] Turn start score set to {current_player.turn_start_score} for player {self.current_player}"
        )
        print(
            f"[DEBUG] Turn start hits set to {current_player.turn_start_hits} for player {self.current_player}"
        )

        # Add Player Ready effect when starting a new turn (2 second duration)
        import time

        current_time = time.time()
        player_colors = {0: (255, 0, 0), 1: (0, 128, 255)}  # Red, Blue
        player_color = player_colors[self.current_player]

        # Check if there's already a player ready effect active for this player
        active_effects = self.turn_effects.get_active_effects()
        has_ready_effect = any(
            e.effect_type == TurnEffectType.PLAYER_READY
            and e.player_id == self.current_player
            for e in active_effects
        )

        if not has_ready_effect:
            self.turn_effects.add_effect(
                TurnEffectType.PLAYER_READY,
                self.current_player,
                current_time,
                f"Player {self.current_player + 1} Ready",
                player_color,
                duration=2.0,  # 2 seconds
            )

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

    def _on_enter_bust_continue(self) -> None:
        """Handle entering the bust continue state"""
        # This state just waits for the player to press A to continue
        # No special initialization needed
        pass

    def process_shot(self, score: int, x: int, y: int) -> Tuple[bool, Optional[str]]:
        """Process a dart shot and return (success, sound_name) where sound_name is the sound to play or None"""
        print(
            f"[DEBUG] Processing shot: score={score}, pos=({x}, {y}), state={self.current_state.value}"
        )

        if self.current_state != GameStateEnum.PLAYING:
            print(f"[DEBUG] Shot ignored - not in PLAYING state")
            return False, None

        # Allow zero-score shots (misses) to count as a thrown dart
        if score < 0:
            print(f"[DEBUG] Shot ignored - invalid negative score {score}")
            return False, None

        # Check if player has already thrown 3 darts (both 501 and cricket modes)
        current_player = self.players[self.current_player]
        if len(current_player.shots) >= 3:
            print(
                f"[DEBUG] Shot ignored - player {self.current_player + 1} already threw 3 darts"
            )
            return False, None

        # Add shot to current player
        self.players[self.current_player].shots.append(score)
        print(f"[DEBUG] Shot added to player {self.current_player}")

        # Process shot based on game mode
        try:
            sound_name = None
            if getattr(self.game_mode, "name", None) == "Cricket":
                print(f"[DEBUG] Processing cricket shot")
                self._process_cricket_shot(score)
            else:
                print(f"[DEBUG] Processing standard shot")
                sound_name = self._process_standard_shot(score)

            # Check win condition
            if self._check_win_condition():
                print(f"[DEBUG] Win condition met - transitioning to GAME_OVER")
                self.change_state(GameStateEnum.GAME_OVER)
                return True, sound_name

            # Check if player has finished their turn (3 darts)
            current_player = self.players[self.current_player]
            if len(current_player.shots) >= 3:
                print(
                    f"[DEBUG] Player {self.current_player + 1} finished turn (3 darts) - waiting for button A"
                )
                # Don't check turn-end effects here - let game.py handle timing
                # Don't auto-switch, just return True to indicate shot was processed
                return True, sound_name

            return True, sound_name

        except Exception as e:
            print(f"[DEBUG] Error processing shot: {e}")
            return False, None

    def _process_standard_shot(self, score: int) -> Optional[str]:
        """Process a shot in standard mode (501)
        Returns the sound name to play, or None if no sound should be played
        """
        player = self.players[self.current_player]
        old_score = player.score

        # Apply score
        new_score = old_score - score
        if new_score < 0:
            # Bust - restore score based on configuration
            if self.bust_restore_to_start_of_turn:
                # Restore to start of turn score
                turn_start_score = old_score + sum(
                    player.shots[:-1]
                )  # Exclude the current busting dart
                player.score = turn_start_score
                print(
                    f"[DEBUG] Bust detected - restored score to start of turn: {player.score}"
                )
            else:
                # Restore to pre-bust (old_score) - current behavior
                player.score = old_score
                print(
                    f"[DEBUG] Bust detected - restored score to pre-bust: {player.score}"
                )
            # Replace the last recorded shot (which was appended before processing) with 0
            if player.shots:
                player.shots[-1] = 0
            # Fill remaining darts to mark turn as finished
            while len(player.shots) < 3:
                player.shots.append(0)
            # Trigger bust effect
            import time

            self.turn_effects.add_effect(
                TurnEffectType.BUST,
                self.current_player,
                time.time(),
                "BUST!",
                (255, 0, 0),  # Red
            )
            print(f"[DEBUG] Bust detected - restored score to pre-bust: {player.score}")
            return "bust"
        else:
            player.score = new_score
            return None

    def _process_cricket_shot(self, score: int) -> None:
        """Process a shot in cricket mode"""
        if not getattr(self.game_mode, "name", None) == "Cricket":
            return

        player = self.players[self.current_player]

        # In cricket, we need to determine the base number from the score
        # The score could be single (×1), double (×2), or triple (×3)
        base_number = None

        # For type-checker: treat game_mode as CricketMode within this branch
        gm = cast("CricketModeType", self.game_mode)

        # Check if score is a cricket target (20, 19, 18, 17, 16, 15, 25)
        if score in gm.cricket_targets:
            base_number = score
        else:
            # Check if score is a multiple of a cricket target
            for target in gm.cricket_targets:
                if score % target == 0 and score // target in [
                    1,
                    2,
                    3,
                ]:  # Single, double, or triple
                    base_number = target
                    break

        if base_number is not None:
            # Increment hit count for this target
            # Defensive: initialize counter if missing to avoid KeyError
            if base_number not in player.hits:
                player.hits[base_number] = 0
            player.hits[base_number] += 1
            print(
                f"[DEBUG] Cricket: {base_number} hit {player.hits[base_number]} times (score was {score})"
            )

            # Award points for closing a number (3rd hit) or getting extra hits after closing
            if player.hits[base_number] >= gm.hits_needed:
                # Award points for this hit (either closing or extra)
                player.score += score  # Award the actual score, not just base number
                print(
                    f"[DEBUG] Cricket: Awarded {score} points for {base_number} (total score: {player.score})"
                )
            else:
                print(
                    f"[DEBUG] Cricket: {base_number} needs {gm.hits_needed - player.hits[base_number]} more hits to close"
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

    def _reset_cricket_turn(self) -> None:
        """Reset cricket mode player to turn start state (for potential future bust functionality)"""
        if not getattr(self.game_mode, "name", None) == "Cricket":
            return

        player = self.players[self.current_player]
        # Reset score and hits to turn start values
        player.score = player.turn_start_score
        player.hits = player.turn_start_hits.copy()
        # Clear all shots from this turn
        player.shots.clear()
        # Fill remaining darts to mark turn as finished
        while len(player.shots) < 3:
            player.shots.append(0)

        print(
            f"[DEBUG] Cricket turn reset - score: {player.turn_start_score}, hits: {player.turn_start_hits}"
        )

    def _check_win_condition(self) -> bool:
        """Check if the current player has won"""
        if getattr(self.game_mode, "name", None) == "Cricket":
            print("[DEBUG] Cricket mode win check - bypassing")
            # Bypass winning logic for Cricket mode for now
            return False
        else:
            return self._check_standard_win()

    def _check_standard_win(self) -> bool:
        """Check win condition for standard mode"""
        return self.players[self.current_player].score == 0

    def _check_cricket_win(self) -> bool:
        """Check win condition for cricket mode"""
        if not getattr(self.game_mode, "name", None) == "Cricket":
            return False

        current_player = self.players[self.current_player]
        opponent = self.players[1 - self.current_player]

        gm = cast("CricketModeType", self.game_mode)

        # Check if current player has closed all numbers
        all_closed = all(
            current_player.hits[target] >= gm.hits_needed
            for target in gm.cricket_targets
        )

        print(f"[DEBUG] Cricket win check - Player {self.current_player + 1}:")
        print(f"[DEBUG]   Score: {current_player.score}")
        print(f"[DEBUG]   Hits: {current_player.hits}")
        print(f"[DEBUG]   All closed: {all_closed}")

        if all_closed:
            # Check if opponent has closed all numbers too
            opponent_closed = all(
                opponent.hits[target] >= gm.hits_needed for target in gm.cricket_targets
            )

            print(f"[DEBUG]   Opponent all closed: {opponent_closed}")

            if opponent_closed:
                # Both closed - check points
                print(
                    f"[DEBUG]   Both closed - checking points: {current_player.score} vs {opponent.score}"
                )
                return current_player.score > opponent.score
            else:
                # Only current player closed - they win
                print(f"[DEBUG]   Only current player closed - they win!")
                return True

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
        # Only allow settings for x01 (StandardMode)
        if self.current_state == GameStateEnum.STARTUP and isinstance(
            self.game_mode, StandardMode
        ):
            self.change_state(GameStateEnum.SETTINGS)

    def back_to_startup(self) -> None:
        """Transition back to startup state from settings"""
        if self.current_state == GameStateEnum.SETTINGS:
            self.change_state(GameStateEnum.STARTUP)

    def toggle_bgm(self) -> None:
        """Toggle BGM on/off"""
        self.bgm_enabled = not self.bgm_enabled
        print(f"[DEBUG] BGM toggled to: {'ON' if self.bgm_enabled else 'OFF'}")

    def navigate_settings_up(self) -> None:
        """Navigate up in settings menu"""
        if self.current_state == GameStateEnum.SETTINGS:
            if self.settings_selected_option > 0:
                self.settings_selected_option -= 1
                self._update_settings_selected_value()

    def navigate_settings_down(self) -> None:
        """Navigate down in settings menu"""
        if self.current_state == GameStateEnum.SETTINGS:
            if self.settings_selected_option < 5:  # 6 options total (0-5)
                self.settings_selected_option += 1
                self._update_settings_selected_value()

    def navigate_settings_left(self) -> None:
        """Navigate left in settings menu (previous value)"""
        if self.current_state == GameStateEnum.SETTINGS:
            current_values = self._get_current_option_values()
            if len(current_values) > 1:
                # Wrap around: if at first value, go to last value
                if self.settings_selected_value == 0:
                    self.settings_selected_value = len(current_values) - 1
                else:
                    self.settings_selected_value -= 1
                self._apply_settings_change()

    def navigate_settings_right(self) -> None:
        """Navigate right in settings menu (next value)"""
        if self.current_state == GameStateEnum.SETTINGS:
            current_values = self._get_current_option_values()
            if len(current_values) > 1:
                # Wrap around: if at last value, go to first value
                if self.settings_selected_value == len(current_values) - 1:
                    self.settings_selected_value = 0
                else:
                    self.settings_selected_value += 1
                self._apply_settings_change()

    def _update_settings_selected_value(self) -> None:
        """Update the selected value index when changing options"""
        if isinstance(self.game_mode, StandardMode):
            if self.settings_selected_option == 0:  # Game variant
                try:
                    self.settings_selected_value = (
                        self.game_mode.available_variants.index(
                            self.game_mode.game_variant
                        )
                    )
                except ValueError:
                    self.settings_selected_value = 0
            elif self.settings_selected_option == 1:  # In option
                try:
                    self.settings_selected_value = (
                        self.game_mode.available_in_options.index(
                            self.game_mode.in_option
                        )
                    )
                except ValueError:
                    self.settings_selected_value = 0
            elif self.settings_selected_option == 2:  # Out option
                try:
                    self.settings_selected_value = (
                        self.game_mode.available_out_options.index(
                            self.game_mode.out_option
                        )
                    )
                except ValueError:
                    self.settings_selected_value = 0
            elif self.settings_selected_option == 3:  # Bull option
                try:
                    self.settings_selected_value = (
                        self.game_mode.available_bull_options.index(
                            self.game_mode.bull_option
                        )
                    )
                except ValueError:
                    self.settings_selected_value = 0
            elif self.settings_selected_option == 4:  # BGM ON/OFF
                self.settings_selected_value = 0 if self.bgm_enabled else 1
            elif self.settings_selected_option == 5:  # SFX ON/OFF
                self.settings_selected_value = 0 if self.sfx_enabled else 1

    def _get_current_option_values(self) -> List:
        """Get the values for the currently selected option"""
        if isinstance(self.game_mode, StandardMode):
            if self.settings_selected_option == 0:  # Game variant
                return self.game_mode.available_variants
            elif self.settings_selected_option == 1:  # In option
                return self.game_mode.available_in_options
            elif self.settings_selected_option == 2:  # Out option
                return self.game_mode.available_out_options
            elif self.settings_selected_option == 3:  # Bull option
                return self.game_mode.available_bull_options
            elif self.settings_selected_option in (4, 5):  # BGM/SFX
                return ["ON", "OFF"]
        return []

    def _apply_settings_change(self) -> None:
        """Apply the current settings selection"""
        if isinstance(self.game_mode, StandardMode):
            current_values = self._get_current_option_values()
            if self.settings_selected_value < len(current_values):
                new_value = current_values[self.settings_selected_value]

                if self.settings_selected_option == 0:  # Game variant
                    self.game_mode.set_game_variant(new_value)
                    # Reinitialize players with new starting scores
                    self._initialize_players()
                    print(
                        f"[DEBUG] Game variant changed to {new_value}, players reinitialized"
                    )
                elif self.settings_selected_option == 1:  # In option
                    self.game_mode.set_in_option(new_value)
                elif self.settings_selected_option == 2:  # Out option
                    self.game_mode.set_out_option(new_value)
                elif self.settings_selected_option == 3:  # Bull option
                    self.game_mode.set_bull_option(new_value)
                elif self.settings_selected_option == 4:  # BGM ON/OFF
                    self.bgm_enabled = new_value == "ON"
                    print(
                        f"[DEBUG] Settings change: BGM -> {'ON' if self.bgm_enabled else 'OFF'}"
                    )
                elif self.settings_selected_option == 5:  # SFX ON/OFF
                    self.sfx_enabled = new_value == "ON"
                    print(
                        f"[DEBUG] Settings change: SFX -> {'ON' if self.sfx_enabled else 'OFF'}"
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

    def _check_turn_end_effects(self, delay_seconds: float = 0.0) -> str:
        """Check for turn-end effects based on the current player's shots
        Returns the sound name to play, or None if no sound should be played
        """
        import time

        current_time = time.time() + delay_seconds
        current_player = self.players[self.current_player]
        shots = current_player.shots

        if len(shots) < 3:
            return None

        # Check if there's already a bust effect active - if so, don't trigger other effects
        active_effects = self.turn_effects.get_active_effects()
        bust_effects = [
            effect
            for effect in active_effects
            if effect.effect_type == TurnEffectType.BUST
        ]
        if bust_effects:
            print(
                f"[DEBUG] Bust effect already active - skipping other turn end effects"
            )
            return None

        # Calculate turn total
        turn_total = sum(shots)

        # Determine sound to play while allowing additional effects to be queued
        sound_name: Optional[str] = None

        # Helper to avoid duplicating same effect repeatedly
        active_effects = self.turn_effects.get_active_effects()

        def has_active(effect_type: TurnEffectType, player_id: int) -> bool:
            return any(
                e.effect_type == effect_type and e.player_id == player_id
                for e in active_effects
            )

        # Check for ton (exactly 180 points) - highest priority
        if turn_total == 180 and not has_active(
            TurnEffectType.TON, self.current_player
        ):
            self.turn_effects.add_effect(
                TurnEffectType.TON,
                self.current_player,
                current_time,
                f"Ton! {turn_total}",
                (255, 0, 255),  # Magenta
            )
            sound_name = "ton"

        # Check for hat trick (3 bulls - 3x25 or 3x50) - but not if it's 180 or 150
        elif (
            len(shots) == 3
            and all(shot in [25, 50] for shot in shots)
            and turn_total not in [150, 180]
            and not has_active(TurnEffectType.HAT_TRICK, self.current_player)
        ):
            self.turn_effects.add_effect(
                TurnEffectType.HAT_TRICK,
                self.current_player,
                current_time,
                f"Hat Trick! {shots[0]} x3",
                (255, 215, 0),  # Gold
            )
            sound_name = "hattrick"

        # Check for high ton (150-179 points)
        elif 150 <= turn_total <= 179 and not has_active(
            TurnEffectType.HIGH_TON, self.current_player
        ):
            self.turn_effects.add_effect(
                TurnEffectType.HIGH_TON,
                self.current_player,
                current_time,
                f"High Ton! {turn_total}",
                (0, 255, 0),  # Green
            )
            sound_name = "highton"

        # Check for low ton (100-149 points)
        elif 100 <= turn_total <= 149 and not has_active(
            TurnEffectType.LOW_TON, self.current_player
        ):
            self.turn_effects.add_effect(
                TurnEffectType.LOW_TON,
                self.current_player,
                current_time,
                f"Low Ton! {turn_total}",
                (255, 165, 0),  # Orange
            )
            sound_name = "lowton"

        # Check for close call (within 20 points of winning in standard mode)
        if getattr(self.game_mode, "name", None) != "Cricket":
            if 0 < current_player.score <= 20 and not current_player.score < 0:
                if not has_active(TurnEffectType.CLOSE_CALL, self.current_player):
                    self.turn_effects.add_effect(
                        TurnEffectType.CLOSE_CALL,
                        self.current_player,
                        current_time,
                        f"Close Call! {current_player.score} left",
                        (255, 165, 0),  # Orange
                    )
                # No specific sound for close call; leave sound_name as-is

        # Return whichever sound was determined above (or None)
        return sound_name

    def get_game_info(self) -> Dict[str, Any]:
        """Get current game information for display"""
        return {
            "current_player": self.current_player,
            "game_mode": self.game_mode,
            "players": self.players,
            "game_won": self.game_won,
            "winner": self.winner,
            "current_state": self.current_state,
            "turn_effects": self.turn_effects,
        }
