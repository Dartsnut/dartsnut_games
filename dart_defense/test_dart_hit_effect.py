"""Unit tests for dart hit VFX timing (no pygame)."""

from dart_hit_effect import DartHitEffect


def test_duration_and_frame_index_caps_at_last_frame():
    d = DartHitEffect(
        anchor=(10.0, 20.0),
        element="frost",
        frame_count=10,
        radius=40.0,
        damage=5.0,
    )
    assert d._duration == 1.0
    d.update(1.5)
    assert d.frame_index() == 9
    assert not d.prune
    assert not d.damage_applied
