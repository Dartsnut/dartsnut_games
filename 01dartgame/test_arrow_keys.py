#!/usr/bin/env python3
"""
Test script to verify arrow key handling in settings
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game_state import GameState, GameStateEnum
from game_modes import StandardMode


def test_arrow_key_navigation():
    """Test arrow key navigation in settings"""
    print("Testing arrow key navigation in settings...")

    # Create game state
    game_state = GameState()

    # Go to settings
    game_state.show_settings()
    assert game_state.current_state == GameStateEnum.SETTINGS
    print("✓ Successfully transitioned to SETTINGS state")

    # Test initial state
    assert game_state.settings_selected_option == 0
    print("✓ Initial selected option is 0 (Game variant)")

    # Test navigate down
    game_state.navigate_settings_down()
    assert game_state.settings_selected_option == 1
    print("✓ Down arrow navigates to option 1 (In option)")

    game_state.navigate_settings_down()
    assert game_state.settings_selected_option == 2
    print("✓ Down arrow navigates to option 2 (Out option)")

    game_state.navigate_settings_down()
    assert game_state.settings_selected_option == 3
    print("✓ Down arrow navigates to option 3 (Bull option)")

    # Test that we can't go below option 3
    game_state.navigate_settings_down()
    assert game_state.settings_selected_option == 3
    print("✓ Can't navigate below option 3")

    # Test navigate up
    game_state.navigate_settings_up()
    assert game_state.settings_selected_option == 2
    print("✓ Up arrow navigates to option 2 (Out option)")

    game_state.navigate_settings_up()
    assert game_state.settings_selected_option == 1
    print("✓ Up arrow navigates to option 1 (In option)")

    game_state.navigate_settings_up()
    assert game_state.settings_selected_option == 0
    print("✓ Up arrow navigates to option 0 (Game variant)")

    # Test that we can't go above option 0
    game_state.navigate_settings_up()
    assert game_state.settings_selected_option == 0
    print("✓ Can't navigate above option 0")

    # Test left/right navigation on Game variant
    game_state.settings_selected_option = 0  # Game variant
    initial_variant = game_state.game_mode.game_variant
    game_state.navigate_settings_right()
    assert game_state.game_mode.game_variant != initial_variant
    print("✓ Right arrow changes game variant")

    game_state.navigate_settings_left()
    assert game_state.game_mode.game_variant == initial_variant
    print("✓ Left arrow changes game variant back")

    # Test left/right navigation on In option
    game_state.settings_selected_option = 1  # In option
    initial_in_option = game_state.game_mode.in_option
    game_state.navigate_settings_right()
    assert game_state.game_mode.in_option != initial_in_option
    print("✓ Right arrow changes in option")

    game_state.navigate_settings_left()
    assert game_state.game_mode.in_option == initial_in_option
    print("✓ Left arrow changes in option back")

    print("\nAll arrow key navigation tests passed! ✓")


if __name__ == "__main__":
    test_arrow_key_navigation()
