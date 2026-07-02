#!/usr/bin/env python3
"""Test AI settings behavior for standalone cricket game."""

from game_state import GameState, GameStateEnum


def test_ai_settings_navigation():
    gs = GameState()
    gs.show_settings()
    assert gs.current_state == GameStateEnum.SETTINGS

    # Move to AI row (BGM=0, SFX=1, AI=2)
    gs.navigate_settings_down()
    gs.navigate_settings_down()
    assert gs.settings_selected_option == 2
    assert gs.ai_level == 0
    assert gs.is_ai_enabled() is False

    gs.navigate_settings_right()
    assert gs.ai_level == 1
    assert gs.is_ai_enabled() is True

    gs.navigate_settings_left()
    assert gs.ai_level == 0

    # Wrap from OFF left to 18
    gs.navigate_settings_left()
    assert gs.ai_level == 18


if __name__ == "__main__":
    test_ai_settings_navigation()
    print("Cricket AI settings test passed.")

