from upgrades import UpgradeMilestone, UpgradeTrack


def test_aoe_radius_increases_on_upgrade():
    milestones = [
        UpgradeMilestone(
            kill_points=1,
            kind="aoe",
            params={"radius_multiplier": 2.0, "damage_multiplier": 1.0},
        )
    ]
    track = UpgradeTrack(milestones)
    base_radius = track.aoe_radius

    applied = track.add_kill_points(1)
    assert applied  # one milestone applied
    track.apply_to_towers([], applied[0])
    assert track.aoe_radius > base_radius


