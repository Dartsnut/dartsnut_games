"""Level progression logic (no pygame dependency — safe for lightweight tests)."""

from typing import Any, Sequence


def should_level_clear(current_wave_index: int, waves_len: int, enemy_count: int) -> bool:
    """True when all waves are finished and no enemies remain on the field."""
    if waves_len <= 0:
        return False
    return current_wave_index >= waves_len and enemy_count == 0


def playfield_transition_blocked(
    dart_hit_effect_count: int,
    game_time: float,
    destroy_anim_duration: float,
    enemies: Sequence[Any],
) -> bool:
    """True while dart-hit VFX or enemy destroy animations should delay PAUSED / LEVEL_CLEAR."""
    if dart_hit_effect_count > 0:
        return True
    for e in enemies:
        if not e.dead:
            continue
        start = float(e.destroy_anim_start_time)
        if start < 0.0:
            return True
        if game_time - start < destroy_anim_duration:
            return True
    return False
