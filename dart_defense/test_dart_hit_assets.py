import os

import pytest

pytest.importorskip("pygame")

from asset_manager import AssetManager


def test_dart_hit_strip_frame_counts_match_sheet_width():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    am = AssetManager(base_dir)
    frames_by_el = am.load_dart_hit_effect_frames()
    assert set(frames_by_el.keys()) == {"arrow", "fire", "frost", "poison"}
    assert len(frames_by_el["frost"]) == 11
    assert len(frames_by_el["fire"]) == 9
    assert len(frames_by_el["poison"]) == 12
    assert len(frames_by_el["arrow"]) == 11
    for strip in frames_by_el.values():
        for surf in strip:
            assert surf.get_size() == (am.DART_HIT_FRAME_W, am.DART_HIT_FRAME_H)
