from level_loader import list_level_names, load_level, natural_level_sort_key


def test_list_level_names_natural_order():
    names = list_level_names()
    assert names == sorted(names, key=natural_level_sort_key)
    assert "level1" in names
    assert "level2" in names
    assert len(names) == 20
    assert names.index("level1") < names.index("level2") < names.index("level10")
    assert all(not n.endswith(".json") for n in names)


def test_load_level_has_required_keys():
    level = load_level("level1")
    assert "path" in level
    assert "enemy_types" in level
    assert "waves" in level
    assert "tower_spawns" in level
    assert "upgrade_milestones" in level


def test_tower_spawn_supports_type_and_level_fields():
    level = load_level("level1")
    for tower in level["tower_spawns"]:
        assert "tower_type" in tower
        assert "tower_level" in tower
        assert tower["tower_type"] in {"archer", "frost", "cannon", "lightning"}
        assert int(tower["tower_level"]) >= 1


def test_level2_loads_and_has_two_waves():
    level = load_level("level2")
    assert len(level["waves"]) == 2
    assert "lives" in level


def test_all_listed_levels_parse():
    for name in list_level_names():
        level = load_level(name)
        assert "path" in level
        assert "waves" in level
        assert len(level["waves"]) >= 1


