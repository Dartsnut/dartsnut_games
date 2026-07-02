#!/usr/bin/env python3
"""Test smart cricket AI targeting helpers."""

import random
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

from game import AI_RATING_PROFILES, DartGame


def _make_game(player_hits, opponent_hits):
    game = DartGame.__new__(DartGame)
    game.dartboard = SimpleNamespace(
        SCORES=[6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5, 20, 1, 18, 4, 13],
        sectors=[[(64, 64)] for _ in range(82)],
    )
    game.game_state = SimpleNamespace(
        get_current_player_data=lambda: SimpleNamespace(hits=player_hits, shots=[]),
        get_opponent_data=lambda: SimpleNamespace(hits=opponent_hits, shots=[]),
    )
    return game


def test_profile_accuracy_monotonic():
    vals = [AI_RATING_PROFILES[i]["accuracy"] for i in range(1, 19)]
    for i in range(1, len(vals)):
        assert vals[i] >= vals[i - 1]


def test_prefers_scoring_on_closed_open_target():
    # AI closed 20; opponent still open on 20 -> should target 20 family score.
    game = _make_game({20: 3, 19: 0, 18: 0, 17: 0, 16: 0, 15: 0, 25: 0}, {20: 1})
    score = game._choose_ai_cricket_target_score(ai_level=14)
    assert score in (20, 40, 60)


def test_prefers_closing_high_targets():
    # No closed numbers, should target 20 family first.
    game = _make_game({20: 0, 19: 0, 18: 0, 17: 0, 16: 0, 15: 0, 25: 0}, {})
    score = game._choose_ai_cricket_target_score(ai_level=8)
    assert score in (20, 40, 60)


def test_sampled_scores_are_non_negative():
    game = _make_game({}, {})
    random.seed(7)
    samples = [game._sample_ai_actual_score(60, ai_level=8) for _ in range(100)]
    assert all(s >= 0 for s in samples)
    assert any(s == 60 for s in samples)
    assert any(s != 60 for s in samples)


if __name__ == "__main__":
    test_profile_accuracy_monotonic()
    test_prefers_scoring_on_closed_open_target()
    test_prefers_closing_high_targets()
    test_sampled_scores_are_non_negative()
    print("Cricket AI targeting test passed.")

