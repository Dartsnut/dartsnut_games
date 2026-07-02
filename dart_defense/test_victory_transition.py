from types import SimpleNamespace

from level_flow import playfield_transition_blocked, should_level_clear

_DESTROY_D = 5.0 / 8.0


def test_should_level_clear_false_at_game_start():
    assert not should_level_clear(0, 1, 0)


def test_should_level_clear_false_while_enemies_remain():
    assert not should_level_clear(1, 1, 2)


def test_should_level_clear_true_after_final_wave_and_empty():
    assert should_level_clear(1, 1, 0)
    assert should_level_clear(2, 2, 0)


def test_should_level_clear_never_true_for_zero_waves():
    assert not should_level_clear(0, 0, 0)


def _enemy(dead: bool, destroy_start: float) -> SimpleNamespace:
    return SimpleNamespace(dead=dead, destroy_anim_start_time=destroy_start)


def test_playfield_blocked_while_dart_vfx_active():
    assert playfield_transition_blocked(1, 10.0, _DESTROY_D, [])


def test_playfield_blocked_while_destroy_anim_incomplete():
    enemies = [_enemy(True, 0.0)]
    assert playfield_transition_blocked(0, 0.3, _DESTROY_D, enemies)


def test_playfield_not_blocked_after_destroy_anim():
    enemies = [_enemy(True, 0.0)]
    assert not playfield_transition_blocked(0, 10.0, _DESTROY_D, enemies)


def test_playfield_blocked_dead_enemy_without_destroy_stamp():
    enemies = [_enemy(True, -1.0)]
    assert playfield_transition_blocked(0, 1.0, _DESTROY_D, enemies)
