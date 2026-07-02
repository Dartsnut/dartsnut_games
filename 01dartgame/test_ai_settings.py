#!/usr/bin/env python3
"""
Test script to verify AI settings navigation and value mapping.
"""

from game_state import GameState, GameStateEnum


def test_ai_settings_navigation_and_values():
    game_state = GameState()
    game_state.show_settings()
    assert game_state.current_state == GameStateEnum.SETTINGS

    # Navigate to AI row (new option index 6)
    for _ in range(6):
        game_state.navigate_settings_down()
    assert game_state.settings_selected_option == 6

    # OFF by default
    game_state._update_settings_selected_value()
    assert game_state.settings_selected_value == 0
    assert game_state.ai_level == 0
    assert game_state.is_ai_enabled() is False

    # Move right once -> level 1
    game_state.navigate_settings_right()
    assert game_state.ai_level == 1
    assert game_state.settings_selected_value == 1
    assert game_state.is_ai_enabled() is True

    # Wrap left from 1 back to OFF
    game_state.navigate_settings_left()
    assert game_state.ai_level == 0
    assert game_state.settings_selected_value == 0

    # Wrap left from OFF -> 18
    game_state.navigate_settings_left()
    assert game_state.ai_level == 18
    assert game_state.settings_selected_value == 18


if __name__ == "__main__":
    test_ai_settings_navigation_and_values()
    print("AI settings test passed.")

