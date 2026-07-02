#!/usr/bin/env python3
"""Test AI pacing behavior for standalone cricket game."""

import sys
from types import SimpleNamespace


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


def _make_fake_game():
    game = DartGame.__new__(DartGame)
    player = SimpleNamespace(shots=[])
    game.frame_count = 100
    game.FPS = 60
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
        ai_level=1,
        is_ai_turn=lambda: True,
        get_current_player_data=lambda: game._fake_player,
    )
    game._get_ai_hit_xy = lambda: (10, 10)
    game._process_single_hit = lambda x, y, dart_index=None: game._fake_player.shots.append(20) or True
    game._switch_calls = 0
    game._perform_player_continue_switch = lambda: setattr(game, "_switch_calls", game._switch_calls + 1)
    return game


def test_pre_throw_delay_and_gap():
    game = _make_fake_game()
    assert game._get_ai_throw_delay_frames() == 240
    game.handle_ai_turn()
    assert len(game._fake_player.shots) == 0
    game.frame_count = game.ai_turn_ready_frame
    game.handle_ai_turn()
    assert len(game._fake_player.shots) == 1
    assert game.ai_next_throw_frame == game.frame_count + 240


def test_throw_gap_scales_with_ai_level():
    game = _make_fake_game()
    game.game_state.ai_level = 18
    assert game._get_ai_throw_delay_frames() == 180
    game.game_state.ai_level = 9
    assert 180 <= game._get_ai_throw_delay_frames() <= 240


def test_delayed_auto_continue():
    game = _make_fake_game()
    game._fake_player.shots = [1, 2, 3]
    assert game._handle_ai_auto_continue() is True
    wait_until = game.ai_auto_continue_frame
    game.frame_count = wait_until - 1
    assert game._handle_ai_auto_continue() is True
    assert game._switch_calls == 0
    game.frame_count = wait_until
    assert game._handle_ai_auto_continue() is True
    assert game._switch_calls == 1


if __name__ == "__main__":
    test_pre_throw_delay_and_gap()
    test_delayed_auto_continue()
    print("Cricket AI pacing test passed.")

