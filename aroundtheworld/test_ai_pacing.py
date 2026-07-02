import os
import sys
import types

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

# Prevent hardware init during import of main.py
sys.modules["pydartsnut"] = types.SimpleNamespace(
    Dartsnut=lambda: types.SimpleNamespace()
)

from main import (
    AI_AUTO_CONTINUE_DELAY_FRAMES,
    AI_PRE_THROW_DELAY_FRAMES,
    AI_THROW_DELAY_MAX_FRAMES,
    AI_THROW_DELAY_MIN_FRAMES,
    get_ai_throw_delay_frames,
)


def test_ai_pacing_constants_meet_expected_delays():
    # Human-like pacing guardrails from feature spec.
    assert AI_PRE_THROW_DELAY_FRAMES > 0
    assert AI_THROW_DELAY_MIN_FRAMES == 180
    assert AI_THROW_DELAY_MAX_FRAMES == 240
    assert AI_AUTO_CONTINUE_DELAY_FRAMES > 0


def test_ai_throw_schedule_progression():
    frame = 100
    ready_frame = frame + AI_PRE_THROW_DELAY_FRAMES
    throw_delay = get_ai_throw_delay_frames(10)
    throw_1 = ready_frame
    throw_2 = throw_1 + throw_delay
    throw_3 = throw_2 + throw_delay
    auto_continue = throw_3 + AI_AUTO_CONTINUE_DELAY_FRAMES

    assert throw_1 > frame
    assert throw_2 > throw_1
    assert throw_3 > throw_2
    assert auto_continue > throw_3


def test_ai_throw_delay_scales_with_level():
    low = get_ai_throw_delay_frames(1)
    mid = get_ai_throw_delay_frames(9)
    high = get_ai_throw_delay_frames(18)

    assert low == AI_THROW_DELAY_MAX_FRAMES
    assert high == AI_THROW_DELAY_MIN_FRAMES
    assert low > mid > high


if __name__ == "__main__":
    test_ai_pacing_constants_meet_expected_delays()
    test_ai_throw_schedule_progression()
    print("test_ai_pacing passed")
