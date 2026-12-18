from party_roles import analyze_party, role_for_class


def party(classes):
    return [{"class_id": class_id} for class_id in classes]


def test_ideal_five_player_composition_is_one_tank_one_healer_three_dps():
    result = analyze_party(party([
        "bastion", "luminar", "rastreador", "duelista", "arcanista"
    ]))
    assert result["ready"] is True
    assert result["ideal"] is True
    assert result["counts"] == {"tank": 1, "healer": 1, "damage": 3, "support": 0}
    assert result["damage_multiplier"] == 1.0


def test_tank_and_healer_are_mandatory_roles():
    no_tank = analyze_party(party([
        "luminar", "rastreador", "duelista", "arcanista", "vinculador"
    ]))
    no_healer = analyze_party(party([
        "bastion", "rastreador", "duelista", "arcanista", "vinculador"
    ]))
    assert no_tank["ready"] is False
    assert any("Tanque" in issue for issue in no_tank["issues"])
    assert no_healer["ready"] is False
    assert any("Sanador" in issue for issue in no_healer["issues"])


def test_missing_dps_is_allowed_but_reduces_party_damage():
    ideal = analyze_party(party([
        "bastion", "luminar", "rastreador", "duelista", "arcanista"
    ]))
    short = analyze_party(party([
        "bastion", "luminar", "rastreador", "tempestario", "vinculador"
    ]))
    assert short["ready"] is True
    assert short["ideal"] is False
    assert short["damage_multiplier"] < ideal["damage_multiplier"]
    assert short["damage_multiplier"] < 0.75


def test_four_or_six_players_cannot_start_a_five_player_expedition():
    assert analyze_party(party(["bastion", "luminar", "rastreador", "duelista"]))["ready"] is False
    assert analyze_party(party([
        "bastion", "luminar", "rastreador", "duelista", "arcanista", "vinculador"
    ]))["ready"] is False


def test_roles_are_derived_from_class_not_the_saved_group_preference():
    assert role_for_class("bastion") == "tank"
    assert role_for_class("luminar") == "healer"
    assert role_for_class("arcanista") == "damage"
    assert role_for_class("tempestario") == "support"
