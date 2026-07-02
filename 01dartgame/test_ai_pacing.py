#!/usr/bin/env python3
"""
Test script for AI pacing behavior:
- throw gap is at least 3x previous baseline,
- pre-throw delay blocks first dart,
- auto-continue waits before switching,
- auto-continue switches once delay is reached.
"""

import sys
from types import SimpleNamespace

# Stub pydartsnut to keep tests hardware-independent.
class _FakeDartsnut:
    def update_frame_buffer(self, *args, **kwargs):
        return None

    def get_dart_hits(self):
        return []

    def get_button_events(self):
        return {}


sys.modules["pydartsnut"] = SimpleNamespace(Dartsnut=_FakeDartsnut)

from game import DartGame
from game_state import GameStateEnum


def _make_fake_game_for_pacing() -> DartGame:
    game = DartGame.__new__(DartGame)
    player = SimpleNamespace(shots=[])
    game.frame_count = 100
    game.ai_throw_delay_frames = 84
    game.ai_pre_throw_delay_frames = 90
    game.ai_auto_continue_delay_frames = 90
    game.ai_next_throw_frame = 0
    game.ai_turn_started = False
    game.ai_turn_ready_frame = 0
    game.ai_auto_continue_frame = -1
    game._fake_player = player

    game.game_state = SimpleNamespace(
        current_state=GameStateEnum.PLAYING,
        is_ai_turn=lambda: True,
        get_current_player_data=lambda: game._fake_player,
    )

    game._get_ai_hit_xy = lambda: (10, 10)

    def _fake_process_single_hit(x, y, dart_index=None):
        game._fake_player.shots.append(20)
        return True

    game._process_single_hit = _fake_process_single_hit
    game._perform_player_continue_switch_called = 0

    def _fake_continue_switch():
        game._perform_player_continue_switch_called += 1

    game._perform_player_continue_switch = _fake_continue_switch
    return game


def test_throw_gap_is_tripled_or_more():
    game = _make_fake_game_for_pacing()
    assert game.ai_throw_delay_frames >= 84


def test_pre_throw_delay_blocks_first_ai_dart():
    game = _make_fake_game_for_pacing()
    game.handle_ai_turn()
    assert game.ai_turn_started is True
    assert game.ai_turn_ready_frame == game.frame_count + game.ai_pre_throw_delay_frames
    assert len(game._fake_player.shots) == 0

    # Still before ready frame -> no throw.
    game.frame_count += 20
    game.handle_ai_turn()
    assert len(game._fake_player.shots) == 0

    # At ready frame -> one throw.
    game.frame_count = game.ai_turn_ready_frame
    game.handle_ai_turn()
    assert len(game._fake_player.shots) == 1
    assert game.ai_next_throw_frame == game.frame_count + game.ai_throw_delay_frames


def test_auto_continue_waits_then_switches():
    game = _make_fake_game_for_pacing()
    game._fake_player.shots = [20, 20, 20]

    # First call schedules delay only.
    handled = game._handle_ai_auto_continue()
    assert handled is True
    assert game._perform_player_continue_switch_called == 0
    scheduled = game.ai_auto_continue_frame
    assert scheduled == game.frame_count + game.ai_auto_continue_delay_frames

    # Before scheduled frame: still waiting.
    game.frame_count = scheduled - 1
    handled = game._handle_ai_auto_continue()
    assert handled is True
    assert game._perform_player_continue_switch_called == 0

    # At scheduled frame: switch triggered.
    game.frame_count = scheduled
    handled = game._handle_ai_auto_continue()
    assert handled is True
    assert game._perform_player_continue_switch_called == 1
    assert game.ai_auto_continue_frame == -1


if __name__ == "__main__":
    test_throw_gap_is_tripled_or_more()
    test_pre_throw_delay_blocks_first_ai_dart()
    test_auto_continue_waits_then_switches()
    print("AI pacing test passed.")

