from main import (
    DartCheckerStateMachine,
    bullet_summary_missing_lines,
    candidate_dart_indices,
    color_to_indices_map,
    display_dart_index,
    display_dart_indices_text,
)


def test_color_to_indices_map_order_and_values():
    assert color_to_indices_map() == {
        "blue": [1, 5, 9],
        "red": [2, 6, 10],
        "green": [3, 7, 11],
        "yellow": [4, 8, 12],
    }


def test_candidate_dart_indices_zero_based_and_dart_twelve_literal():
    assert candidate_dart_indices(0) == (1,)
    assert candidate_dart_indices(10) == (11,)
    assert candidate_dart_indices(11) == (12,)
    assert candidate_dart_indices(12) == (12,)


def test_display_dart_indices_are_zero_based():
    assert display_dart_index(1) == 0
    assert display_dart_index(12) == 11
    assert display_dart_indices_text([1, 5, 12]) == "0,4,11"
    assert display_dart_indices_text([]) == "-"


def test_bullet_mode_tracks_slots_like_dart_indices():
    machine = DartCheckerStateMachine()
    machine.start_mode("bullet")
    machine.handle_bullet_hits([(0, 0, 0), (10, 0, 0)])
    assert machine.detected_bullets == {1, 11}
    assert machine.bullet_check_complete() is False


def test_bullet_mode_a_goes_to_summary_anytime():
    machine = DartCheckerStateMachine()
    machine.start_mode("bullet")
    for raw in range(11):
        machine.handle_bullet_hits([(raw, 0, 0)])
    machine.confirm_bullet_check()
    assert machine.screen == "summary"
    assert machine.summary_lines() == ["missing", "11"]
    machine.reset()
    machine.start_mode("bullet")
    for raw in range(12):
        machine.handle_bullet_hits([(raw, 0, 0)])
    machine.confirm_bullet_check()
    assert machine.screen == "summary"
    assert machine.summary_lines() == ["missing", "-"]


def test_bullet_mode_a_finishes_early_to_summary():
    machine = DartCheckerStateMachine()
    machine.start_mode("bullet")
    machine.handle_bullet_hits([(0, 0, 0)])
    machine.confirm_bullet_check()
    assert machine.screen == "summary"
    assert machine.summary_lines() == [
        "missing",
        "1,2,3,4",
        "5,6,7,8",
        "9,10,11",
    ]


def test_bullet_summary_missing_lines_splits_three_rows():
    assert bullet_summary_missing_lines([]) == ["-"]
    assert bullet_summary_missing_lines([12]) == ["11"]
    assert bullet_summary_missing_lines(list(range(1, 13))) == [
        "0,1,2,3",
        "4,5,6,7",
        "8,9,10,11",
    ]


def test_dart_mode_tracks_all_twelve_indices():
    machine = DartCheckerStateMachine()
    machine.start_mode("dart")
    assert machine.screen == "dart_check"
    assert machine.detected_darts == set()
    # 0-based: raw 0 → dart 1; dart 12 as raw 11 or literal 12.
    machine.handle_dart_hits([(0, 0, 0), (11, 0, 0)])
    assert machine.detected_darts == {1, 12}
    assert machine.dart_check_complete() is False


def test_dart_mode_a_goes_to_summary_anytime():
    machine = DartCheckerStateMachine()
    machine.start_mode("dart")
    # 0-based: darts 1,5,9 → raw 0,4,8
    machine.handle_dart_hits([(0, 0, 0), (4, 0, 0), (8, 0, 0)])
    machine.confirm_dart_check()
    assert machine.screen == "summary"
    lines = machine.summary_lines()
    assert lines[0] == "missing index"
    assert lines[1] == "blue: -"


def test_dart_mode_a_finishes_early_to_summary():
    machine = DartCheckerStateMachine()
    machine.start_mode("dart")
    machine.handle_dart_hits([(0, 0, 0)])
    machine.confirm_dart_check()
    assert machine.screen == "summary"
    lines = machine.summary_lines()
    assert lines[0] == "missing index"
    assert lines[1] == "blue: 4,8"
    assert "red:" in lines[2]


def test_dart_mode_summary_all_hit():
    machine = DartCheckerStateMachine()
    machine.start_mode("dart")
    for raw in range(12):
        machine.handle_dart_hits([(raw, 0, 0)])
    machine.confirm_dart_check()
    assert machine.screen == "summary"
    lines = machine.summary_lines()
    assert all(line.endswith(": -") for line in lines[1:])


def test_dart_mode_accepts_zero_based_hit_index():
    machine = DartCheckerStateMachine()
    machine.start_mode("dart")
    machine.handle_dart_hits([(0, 0, 0)])
    assert 1 in machine.detected_darts


def test_dart_twelve_raw_eleven_does_not_light_eleven():
    machine = DartCheckerStateMachine()
    machine.start_mode("dart")
    machine.handle_dart_hits([(11, 0, 0)])
    assert machine.detected_darts == {12}
