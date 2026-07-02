import os
import sys
import types

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

# Prevent hardware init during import of main.py
sys.modules["pydartsnut"] = types.SimpleNamespace(
    Dartsnut=lambda: types.SimpleNamespace()
)

import numpy as np

from main import (
    GAME_MODE_DOUBLE,
    GAME_MODE_NORMAL,
    GAME_MODE_TRIPLE,
    choose_ai_target,
    sample_ai_actual_from_intent,
)


class _FakeDartboard:
    SCORES = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5]


def test_choose_ai_target_follows_mode_and_target():
    np.random.seed(7)
    assert choose_ai_target(12, GAME_MODE_DOUBLE, 10) == 24
    assert choose_ai_target(7, GAME_MODE_TRIPLE, 10) == 21

    normal_target = choose_ai_target(9, GAME_MODE_NORMAL, 12)
    assert normal_target in (9, 18, 27)

    bull_target = choose_ai_target(0, GAME_MODE_NORMAL, 18)
    assert bull_target in (25, 50)


def test_sampled_ai_scores_are_non_negative():
    np.random.seed(11)
    board = _FakeDartboard()
    samples = [sample_ai_actual_from_intent(board, 20, 12) for _ in range(100)]
    assert all(s >= 0 for s in samples)
    assert any(s == 20 for s in samples)


if __name__ == "__main__":
    test_choose_ai_target_follows_mode_and_target()
    test_sampled_ai_scores_are_non_negative()
    print("test_ai_targeting passed")
