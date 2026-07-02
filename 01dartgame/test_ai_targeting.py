#!/usr/bin/env python3
"""
Test script to verify AI targeting helper behavior.
"""

import random
import sys
from types import SimpleNamespace

# Stub pydartsnut so importing game.py does not require hardware shared memory.
class _FakeDartsnut:
    def update_frame_buffer(self, *args, **kwargs):
        return None

    def get_dart_hits(self):
        return []

    def get_button_events(self):
        return {}


sys.modules["pydartsnut"] = SimpleNamespace(Dartsnut=_FakeDartsnut)

from game import AI_RATING_PROFILES, DartGame


def _make_fake_game() -> DartGame:
    game = DartGame.__new__(DartGame)
    game.dartboard = SimpleNamespace(
        SCORES=[6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5, 20, 1, 18, 4, 13],
        sectors=[[(64, 64)] for _ in range(82)],
    )
    game.game_state = SimpleNamespace(
        current_player=1,
        ai_level=12,
        game_mode=SimpleNamespace(in_option="single", out_option="double", bull_option="25/50"),
        get_current_player_data=lambda: SimpleNamespace(
            score=40, shots=[], double_in_satisfied=True
        ),
    )
    return game


def test_ai_profile_monotonic_accuracy():
    accuracies = [AI_RATING_PROFILES[level]["accuracy"] for level in range(1, 19)]
    for i in range(1, len(accuracies)):
        assert accuracies[i] >= accuracies[i - 1]


def test_ai_choose_double_out_finish_when_available():
    game = _make_fake_game()
    score = game._choose_ai_target_score(ai_level=18)
    # Remaining is 40 with double-out; AI should attempt D20 (score 40).
    assert score == 40


def test_ai_sampled_scores_stay_reasonable():
    game = _make_fake_game()
    random.seed(42)
    samples = [game._sample_ai_actual_score(60, ai_level=8) for _ in range(200)]
    # Should produce at least one direct hit and at least one miss variant.
    assert any(s == 60 for s in samples)
    assert any(s != 60 for s in samples)
    # No negative scores should be produced.
    assert all(s >= 0 for s in samples)


if __name__ == "__main__":
    test_ai_profile_monotonic_accuracy()
    test_ai_choose_double_out_finish_when_available()
    test_ai_sampled_scores_stay_reasonable()
    print("AI targeting test passed.")

