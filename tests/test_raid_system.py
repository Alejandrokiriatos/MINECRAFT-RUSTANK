from community_systems import (
    accept_raid_invite, claim_raid_rewards, create_raid_group,
    get_raid_group_for_character, invite_raid_member, save_raid_run,
    set_raid_member_role,
)
from database import GameDatabase
from item_data import NORMAL_DUNGEON_GEAR_SETS, get_item
from raid_data import RAIDS, RAID_PARTY_SIZE
from raid_engine import _validate_composition, simulate_raid


def make_raid_hero(db, telegram_id, username, name, class_id):
    db.upsert_user(telegram_id, username, name)
    races = {
        "bastion":"auralis", "sepulcral":"brumarios",
        "luminar":"auralis", "guardaverde":"auralis",
        "rastreador":"brumarios", "duelista":"brumarios",
        "arcanista":"auralis", "vinculador":"brumarios",
        "tempestario":"keldran", "juramentado":"auralis",
    }
    return db.create_character(telegram_id, name, "pacto", races[class_id], class_id)


def test_raid_catalog_has_four_level_bands_and_three_original_bosses_each():
    assert len(RAIDS) == 4
    seen = set()
    for raid in RAIDS.values():
        assert 1 <= raid["min_level"] <= raid["max_level"] <= 40
        assert raid["minimum_gear_pieces"] == 7
        assert len(raid["bosses"]) == 3
        for boss in raid["bosses"]:
            assert boss["id"] not in seen
            seen.add(boss["id"])
            assert len(boss["phases"]) >= 2
        assert all(get_item(item_id) for item_id in raid["gear_items"])
    assert len(seen) == 12


def test_normal_dungeon_gear_sets_are_seven_valid_pieces_per_tier():
    for tier, item_ids in NORMAL_DUNGEON_GEAR_SETS.items():
        assert len(item_ids) == 7
        items = [get_item(item_id) for item_id in item_ids]
        assert all(item and item.get("normal_dungeon_tier") == tier for item in items)
        assert len({item["slot"] for item in items}) == 7


def test_raid_requires_two_tanks_two_assigned_healers_and_four_dps():
    members = [
        {"role":"tank","tank_assignment":"main"},
        {"role":"tank","tank_assignment":"off"},
        {"role":"healer","healing_assignment":"tank"},
        {"role":"healer","healing_assignment":"raid"},
        {"role":"damage"}, {"role":"damage"}, {"role":"damage"},
        {"role":"damage"}, {"role":"damage"}, {"role":"damage"},
    ]
    assert len(members) == RAID_PARTY_SIZE
    assert _validate_composition(members) == {
        "tank":2,"healer":2,"damage":6,"support":0,
    }


def test_raid_rejects_missing_tank_or_specialized_healing():
    missing_tank = [
        {"role":"tank","tank_assignment":"main"},
        {"role":"healer","healing_assignment":"tank"},
        {"role":"healer","healing_assignment":"raid"},
        *[{"role":"damage"} for _ in range(7)],
    ]
    try:
        _validate_composition(missing_tank)
        assert False, "debe exigir dos tanques"
    except ValueError as exc:
        assert "dos tanques" in str(exc)

    missing_raid_healer = [
        {"role":"tank","tank_assignment":"main"},
        {"role":"tank","tank_assignment":"off"},
        {"role":"healer","healing_assignment":"tank"},
        {"role":"healer","healing_assignment":"tank"},
        *[{"role":"damage"} for _ in range(6)],
    ]
    try:
        _validate_composition(missing_raid_healer)
        assert False, "debe exigir sanación de banda"
    except ValueError as exc:
        assert "sanador" in str(exc)


def test_raid_can_be_formed_without_guild_and_invites_ten_distinct_accounts(tmp_path):
    db = GameDatabase(tmp_path / "raid-group.sqlite3")
    db.initialize()
    classes = [
        "bastion","sepulcral","luminar","guardaverde",
        "rastreador","duelista","arcanista","vinculador",
        "tempestario","bastion",
    ]
    characters = [
        make_raid_hero(db, 9500+i, f"raiduser{i}", f"RaidHero{i}", class_id)
        for i, class_id in enumerate(classes)
    ]
    group_id = create_raid_group(db, characters[0], "bastion_vigilia")
    assert isinstance(group_id, int)
    for index in range(1, 10):
        assert invite_raid_member(db, characters[0], f"raiduser{index}") == "sent"
        assert accept_raid_invite(db, 9500+index, characters[index]) == "joined"
    group = get_raid_group_for_character(db, characters[0])
    assert group and group["status"] == "ready"
    assert len(group["members"]) == 10
    assert db.get_character(characters[0], 9500) is not None
    with db.connection() as conn:
        assert conn.execute(
            "SELECT COUNT(*) FROM game_guild_members WHERE character_id IN (%s)" %
            ",".join("?" for _ in characters), characters
        ).fetchone()[0] == 0
    assert invite_raid_member(db, characters[0], "raiduser1") == "already_in_raid"
    assert set_raid_member_role(db, characters[0], "tank", tank_assignment="main")
    assert set_raid_member_role(db, characters[1], "tank", tank_assignment="off")
    assert set_raid_member_role(db, characters[2], "healer", healing_assignment="tank")
    assert set_raid_member_role(db, characters[3], "healer", healing_assignment="raid")
    for index in range(4, 10):
        assert set_raid_member_role(db, characters[index], "damage")
    result = {
        "success": True,
        "rewards": [
            {"character_id": cid, "role": "tank" if i < 2 else "healer" if i < 4 else "damage",
             "hp_remaining": 0, "xp": 0, "gold": 0, "item_id": None}
            for i, cid in enumerate(characters)
        ],
    }
    run_id = save_raid_run(db, group_id, "bastion_vigilia", 17, result)
    assert run_id is not None
    assert claim_raid_rewards(db, run_id, characters[0]) is not None
    assert claim_raid_rewards(db, run_id, characters[0]) is None


def test_first_raid_is_completable_with_full_normal_dungeon_gear_and_valid_roles(tmp_path):
    db = GameDatabase(tmp_path / "raid-simulation.sqlite3")
    db.initialize()
    classes = [
        "bastion","sepulcral","luminar","guardaverde",
        "rastreador","duelista","arcanista","vinculador",
        "tempestario","bastion",
    ]
    characters = [
        make_raid_hero(db, 9700+i, f"raidtest{i}", f"RaidTest{i}", class_id)
        for i, class_id in enumerate(classes)
    ]
    group_id = create_raid_group(db, characters[0], "bastion_vigilia")
    for index in range(1, 10):
        assert invite_raid_member(db, characters[0], f"raidtest{index}") == "sent"
        assert accept_raid_invite(db, 9700+index, characters[index]) == "joined"
    assignments = [
        ("tank","","main"), ("tank","","off"),
        ("healer","tank",""), ("healer","raid",""),
        ("damage","",""), ("damage","",""), ("damage","",""),
        ("damage","",""), ("damage","",""), ("damage","",""),
    ]
    for cid, (role, healing, tank) in zip(characters, assignments):
        assert set_raid_member_role(db, cid, role, healing, tank)
        with db.connection() as conn:
            conn.execute("UPDATE characters SET level=10 WHERE id=?", (cid,))
            db._apply_level_growth(conn, cid, 10)
            conn.execute("UPDATE character_stats SET hp=max_hp WHERE character_id=?", (cid,))
        for item_id in NORMAL_DUNGEON_GEAR_SETS[1]:
            item = get_item(item_id)
            assert db.add_item(cid, item_id)
            assert db.equip_item(cid, item_id, item["slot"])
    result = simulate_raid(db, characters, "bastion_vigilia", seed=17)
    assert result["party_size"] == 10
    assert len(result["encounters"]) == 3
    assert result["success"], result["encounters"]
    assert all(reward["item_id"] for reward in result["rewards"])
