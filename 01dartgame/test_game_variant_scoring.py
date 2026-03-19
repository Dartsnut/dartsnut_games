#!/usr/bin/env python3
"""
Test script to verify that game variant changes update player scores
"""

import sys
import os
import pygame

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize pygame for testing
pygame.init()

from game_state import GameState, GameStateEnum
from game_modes import StandardMode


def test_game_variant_scoring():
    """Test that game variant changes update player scores"""
    print("Testing game variant scoring functionality...")

    # Create game state
    game_state = GameState()

    # Verify initial state (should be 501)
    assert isinstance(game_state.game_mode, StandardMode)
    assert game_state.game_mode.game_variant == 501
    assert game_state.game_mode.name == "501"
    print("✓ Initial game variant is 501")

    # Check initial player scores
    player1_score = game_state.players[0].score
    player2_score = game_state.players[1].score
    assert player1_score == 501
    assert player2_score == 501
    print(f"✓ Initial player scores are {player1_score} and {player2_score}")

    # Go to settings
    game_state.show_settings()
    assert game_state.current_state == GameStateEnum.SETTINGS
    print("✓ Successfully transitioned to SETTINGS state")

    # Navigate to game variant option (option 0)
    game_state.settings_selected_option = 0
    game_state._update_settings_selected_value()
    print("✓ Selected game variant option")

    # Change to 301 variant
    game_state.settings_selected_value = 0  # 301 is first in the list
    game_state._apply_settings_change()

    # Verify game variant changed
    assert game_state.game_mode.game_variant == 301
    assert game_state.game_mode.name == "301"
    print("✓ Game variant changed to 301")

    # Verify player scores updated
    player1_score = game_state.players[0].score
    player2_score = game_state.players[1].score
    assert player1_score == 301
    assert player2_score == 301
    print(f"✓ Player scores updated to {player1_score} and {player2_score}")

    # Change to 701 variant
    game_state.settings_selected_value = (
        2  # 701 is third in the list [301, 501, 701, 901, 1101, 1501]
    )
    game_state._apply_settings_change()

    # Verify game variant changed
    assert game_state.game_mode.game_variant == 701
    assert game_state.game_mode.name == "701"
    print("✓ Game variant changed to 701")

    # Verify player scores updated
    player1_score = game_state.players[0].score
    player2_score = game_state.players[1].score
    assert player1_score == 701
    assert player2_score == 701
    print(f"✓ Player scores updated to {player1_score} and {player2_score}")

    # Change to 1501 variant (last in list)
    game_state.settings_selected_value = 5  # 1501 is last in the list
    game_state._apply_settings_change()

    # Verify game variant changed
    assert game_state.game_mode.game_variant == 1501
    assert game_state.game_mode.name == "1501"
    print("✓ Game variant changed to 1501")

    # Verify player scores updated
    player1_score = game_state.players[0].score
    player2_score = game_state.players[1].score
    assert player1_score == 1501
    assert player2_score == 1501
    print(f"✓ Player scores updated to {player1_score} and {player2_score}")

    # Test that other settings don't affect scores
    game_state.settings_selected_option = 1  # In option
    game_state.settings_selected_value = 1  # Change to "double"
    game_state._apply_settings_change()

    # Scores should remain the same
    player1_score = game_state.players[0].score
    player2_score = game_state.players[1].score
    assert player1_score == 1501
    assert player2_score == 1501
    print("✓ Other settings changes don't affect player scores")

    print("\nAll game variant scoring tests passed! ✓")


if __name__ == "__main__":
    test_game_variant_scoring()
