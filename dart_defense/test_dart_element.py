from dart_element import element_key_for_dart_index


def test_slot_pattern_matches_mathdarts_blue_red_green_yellow():
    # indices 0,4,8 -> blue -> frost
    assert element_key_for_dart_index(0) == "frost"
    assert element_key_for_dart_index(4) == "frost"
    # 1,5 -> red -> arrow
    assert element_key_for_dart_index(1) == "arrow"
    # 2,6 -> green -> poison
    assert element_key_for_dart_index(2) == "poison"
    # 3,7 -> yellow -> fire
    assert element_key_for_dart_index(3) == "fire"


def test_all_four_elements_reachable():
    seen = {element_key_for_dart_index(i) for i in range(4)}
    assert seen == {"arrow", "fire", "poison", "frost"}
