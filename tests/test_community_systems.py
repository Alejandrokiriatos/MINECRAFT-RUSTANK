from concurrent.futures import ThreadPoolExecutor

from community_systems import (
    accept_friend,
    accept_group_invite,
    accept_guild_invite,
    apply_referral_milestone,
    claim_dungeon_rewards,
    buy_market_listing,
    cancel_market_listing,
    create_group,
    create_guild,
    create_market_listing,
    get_group_for_character,
    get_guild_for_character,
    list_public_guilds,
    join_public_guild,
    get_market_listings,
    get_referral_code,
    incoming_friend_requests,
    incoming_guild_invites,
    invite_group_friend,
    invite_guild_friend,
    list_friends,
    register_referral,
    request_friend,
    search_players,
    post_guild_message,
    recent_guild_messages,
    set_guild_member_role,
    kick_guild_member,
    leave_group,
    post_group_message,
    recent_group_messages,
    set_group_role,
    leave_guild,
    save_dungeon_run,
    unclaimed_dungeon_rewards,
)
from dungeon_data import available_dungeons
from dungeon_engine import _profile_for_expedition, simulate_dungeon


def make_hero(db, telegram_id, username, name, class_id="bastion"):
    db.upsert_user(telegram_id, username, name)
    race_by_class = {
        "bastion": "auralis", "juramentado": "auralis", "luminar": "auralis",
        "rastreador": "brumarios", "duelista": "brumarios", "tempestario": "nymari",
        "arcanista": "auralis", "vinculador": "brumarios", "guardaverde": "auralis",
        "sepulcral": "brumarios",
    }
    return db.create_character(
        telegram_id, name, "pacto", race_by_class[class_id], class_id
    )


def set_gold(db, character_id, amount):
    with db.connection() as conn:
        conn.execute("UPDATE characters SET gold=? WHERE id=?", (amount, character_id))


def item_quantity(db, character_id, item_id):
    return next(
        (row["quantity"] for row in db.get_items(character_id) if row["item_id"] == item_id),
        0,
    )


def test_friend_requests_are_owner_checked_and_mutually_accepted(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "friends.sqlite3")
    db.initialize()
    make_hero(db, 1001, "alpha", "AlphaHero")
    make_hero(db, 1002, "beta", "BetaHero")

    assert request_friend(db, 1001, "@beta") == "sent"
    assert len(incoming_friend_requests(db, 1002)) == 1
    assert request_friend(db, 1002, "alpha") == "accepted"
    assert [friend["telegram_id"] for friend in list_friends(db, 1001)] == [1002]
    assert accept_friend(db, 1002, 1001) is False


def test_email_only_accounts_can_search_request_and_accept_friends(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "email-friends.sqlite3")
    db.initialize()
    # Las cuentas web por correo usan IDs internos negativos y no tienen username.
    make_hero(db, -101, None, "LunaAzul")
    make_hero(db, -202, None, "DragonRojo")

    results = search_players(db, -101, "dragon")
    assert len(results) == 1
    assert results[0]["identifier"] == "DragonRojo"
    assert results[0]["status"] is None

    assert request_friend(db, -101, "DragonRojo") == "sent"
    incoming = incoming_friend_requests(db, -202)
    assert len(incoming) == 1
    assert incoming[0]["character_name"] == "LunaAzul"
    assert search_players(db, -202, "luna")[0]["status"] == "pending_received"

    from game_service import friend_accept, friends_view

    accepted = friend_accept(db, -202, "LUNAAZUL")
    assert [f["telegram_id"] for f in accepted["friends"]] == [-101]
    assert [f["telegram_id"] for f in friends_view(db, -101)["friends"]] == [-202]
    # Repetir la consulta tras aceptar desde otro cliente no debe ocultar la amistad.
    again = friend_accept(db, -202, "LunaAzul")
    assert [f["telegram_id"] for f in again["friends"]] == [-101]
    assert search_players(db, -101, "dragon")[0]["status"] == "friends"


def test_referral_is_single_use_and_rewards_both_accounts_at_level_five(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "referrals.sqlite3")
    db.initialize()
    referrer = make_hero(db, 2001, "referrer", "ReferrerHero")
    referred = make_hero(db, 2002, "referred", "ReferredHero")
    code = get_referral_code(db, 2001)

    assert code
    assert register_referral(db, 2001, code) == "self"
    assert register_referral(db, 2002, code) == "registered"
    assert register_referral(db, 2002, code) == "already_registered"
    with db.connection() as conn:
        assert apply_referral_milestone(conn, referred, 4) is False
        assert apply_referral_milestone(conn, referred, 5) is True
        assert apply_referral_milestone(conn, referred, 8) is False
    assert db.get_character(referrer, 2001)["gold"] == 100
    assert db.get_character(referred, 2002)["gold"] == 100


def test_market_purchase_transfers_item_and_currency_atomically(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "market.sqlite3")
    db.initialize()
    seller = make_hero(db, 3001, "seller", "SellerHero")
    buyer = make_hero(db, 3002, "buyer", "BuyerHero")
    assert db.add_item(seller, "aster_blade", 2)
    set_gold(db, buyer, 1000)

    listing_id = create_market_listing(db, seller, "aster_blade", 2, 200)
    assert listing_id is not None
    assert item_quantity(db, seller, "aster_blade") == 0
    result = buy_market_listing(db, buyer, listing_id)
    assert result["fee"] == 10
    assert result["seller_receives"] == 190
    assert db.get_character(buyer, 3002)["gold"] == 800
    assert db.get_character(seller, 3001)["gold"] == 190
    assert item_quantity(db, buyer, "aster_blade") == 2
    assert buy_market_listing(db, buyer, listing_id) is None


def test_market_blocks_self_purchase_and_cancel_restores_inventory(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "market-cancel.sqlite3")
    db.initialize()
    seller = make_hero(db, 3101, "seller2", "SellerTwo")
    assert db.add_item(seller, "aster_blade", 1)
    listing_id = create_market_listing(db, seller, "aster_blade", 1, 50)
    assert listing_id is not None
    assert buy_market_listing(db, seller, listing_id) is None
    assert cancel_market_listing(db, seller, listing_id) is True
    assert item_quantity(db, seller, "aster_blade") == 1
    assert cancel_market_listing(db, seller, listing_id) is False


def test_market_double_purchase_can_only_be_settled_once(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "market-race.sqlite3")
    db.initialize()
    seller = make_hero(db, 3201, "seller3", "SellerThree")
    buyer_a = make_hero(db, 3202, "buyer3a", "BuyerThreeA")
    buyer_b = make_hero(db, 3203, "buyer3b", "BuyerThreeB")
    assert db.add_item(seller, "aster_blade", 1)
    set_gold(db, buyer_a, 1000)
    set_gold(db, buyer_b, 1000)
    listing_id = create_market_listing(db, seller, "aster_blade", 1, 100)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda cid: buy_market_listing(db, cid, listing_id),
            [buyer_a, buyer_b],
        ))
    assert sum(result is not None for result in results) == 1
    assert sum(item_quantity(db, cid, "aster_blade") for cid in (buyer_a, buyer_b)) == 1


def test_group_invites_require_friendship_and_accept_owned_character(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "groups.sqlite3")
    db.initialize()
    leader = make_hero(db, 4001, "leader", "LeaderHero")
    member = make_hero(db, 4002, "member", "MemberHero")
    assert request_friend(db, 4001, "member") == "sent"
    assert accept_friend(db, 4002, 4001) is True

    group_id = create_group(db, leader)
    assert group_id is not None
    assert invite_group_friend(db, leader, 4002) == "sent"
    assert accept_group_invite(db, 4002, member, group_id) is True
    group = get_group_for_character(db, leader)
    assert group["id"] == group_id
    assert {row["id"] for row in group["members"]} == {leader, member}
    assert accept_group_invite(db, 4002, member, group_id) is False


def test_expired_market_listing_returns_item_to_seller(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "market-expiry.sqlite3")
    db.initialize()
    seller = make_hero(db, 5001, "seller4", "SellerFour")
    assert db.add_item(seller, "aster_blade", 1)
    listing_id = create_market_listing(db, seller, "aster_blade", 1, 75)
    with db.connection() as conn:
        conn.execute(
            "UPDATE market_listings SET expires_at='2000-01-01 00:00:00' WHERE id=?",
            (listing_id,),
        )
    assert get_market_listings(db) == []
    assert item_quantity(db, seller, "aster_blade") == 1


def make_level_five_hero(db, telegram_id, username, name, class_id="bastion"):
    character_id = make_hero(db, telegram_id, username, name, class_id)
    with db.connection() as conn:
        conn.execute(
            "UPDATE characters SET level=5,xp=0 WHERE id=?", (character_id,)
        )
        conn.execute(
            """UPDATE character_stats
               SET hp=190,max_hp=190,attack=20,defense=8,growth_level=5
               WHERE character_id=?""",
            (character_id,),
        )
    return character_id


def test_first_dungeon_unlocks_at_level_five_and_not_before():
    assert available_dungeons(4) == []
    assert [row["id"] for row in available_dungeons(5)] == ["camera_cartografica"]


def test_dungeon_simulation_is_reproducible_and_does_not_award_rewards_itself(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "dungeon-simulation.sqlite3")
    db.initialize()
    heroes = [
        make_level_five_hero(db, 6001, "dungeon_a", "DungeonHeroA", "bastion"),
        make_level_five_hero(db, 6002, "dungeon_b", "DungeonHeroB", "luminar"),
        make_level_five_hero(db, 6003, "dungeon_c", "DungeonHeroC", "rastreador"),
        make_level_five_hero(db, 6004, "dungeon_d", "DungeonHeroD", "duelista"),
        make_level_five_hero(db, 6005, "dungeon_e", "DungeonHeroE", "arcanista"),
    ]
    before = [db.get_character(hero, 6001 + index) for index, hero in enumerate(heroes)]

    first = simulate_dungeon(db, heroes, "camera_cartografica", "normal", seed=77)
    second = simulate_dungeon(db, heroes, "camera_cartografica", "normal", seed=77)

    assert first == second
    assert first["success"] is True
    assert first["dungeon_id"] == "camera_cartografica"
    assert first["party_size"] == 5
    assert first["party_roles"]["tank"] == 1
    assert first["party_roles"]["healer"] == 1
    assert first["party_roles"]["damage"] == 3
    assert len(first["encounters"]) == 3
    assert {row["character_id"] for row in first["rewards"]} == set(heroes)
    after = [db.get_character(hero, 6001 + index) for index, hero in enumerate(heroes)]
    assert [row["gold"] for row in after] == [row["gold"] for row in before]
    assert [row["xp"] for row in after] == [row["xp"] for row in before]


def test_dungeon_requires_level_and_rejects_duplicate_or_oversized_party(tmp_path):
    import pytest
    from database import GameDatabase

    db = GameDatabase(tmp_path / "dungeon-validation.sqlite3")
    db.initialize()
    low_party = [
        make_hero(db, 6101 + index, f"dungeon_low_{index}", f"DungeonLow{index}")
        for index in range(5)
    ]
    with pytest.raises(ValueError, match="requiere nivel"):
        simulate_dungeon(db, low_party, "camera_cartografica", "normal", seed=1)
    high = make_level_five_hero(db, 6102, "dungeon_high", "DungeonHigh")
    with pytest.raises(ValueError, match="distintos"):
        simulate_dungeon(db, [high, high], "camera_cartografica", "normal", seed=1)
    for party_size in range(1, 5):
        incomplete = [
            make_level_five_hero(
                db, 6120 + party_size * 10 + index,
                f"incomplete_{party_size}_{index}", f"Incomplete{party_size}{index}",
            )
            for index in range(party_size)
        ]
        with pytest.raises(ValueError, match="exactamente cinco"):
            simulate_dungeon(db, incomplete, "camera_cartografica", "normal", seed=1)
    oversized = [
        make_level_five_hero(db, 6110 + index, f"dungeon_party_{index}", f"DungeonParty{index}")
        for index in range(6)
    ]
    with pytest.raises(ValueError, match="exactamente cinco"):
        simulate_dungeon(db, oversized, "camera_cartografica", "normal", seed=1)


def test_dungeon_requires_tank_and_healer_but_allows_missing_dps_with_penalty(tmp_path):
    import pytest
    from database import GameDatabase

    db = GameDatabase(tmp_path / "dungeon-role-composition.sqlite3")
    db.initialize()

    no_healer = [
        make_level_five_hero(db, 6150 + i, f"no_healer_{i}", f"NoHealer{i}", "bastion")
        for i in range(5)
    ]
    with pytest.raises(ValueError, match="Sanador"):
        simulate_dungeon(db, no_healer, "camera_cartografica", "normal", seed=4)

    no_tank = [
        make_level_five_hero(db, 6160, "no_tank_heal", "NoTankHeal", "luminar"),
        make_level_five_hero(db, 6161, "no_tank_dps1", "NoTankDps1", "rastreador"),
        make_level_five_hero(db, 6162, "no_tank_dps2", "NoTankDps2", "duelista"),
        make_level_five_hero(db, 6163, "no_tank_dps3", "NoTankDps3", "arcanista"),
        make_level_five_hero(db, 6164, "no_tank_support", "NoTankSupport", "tempestario"),
    ]
    with pytest.raises(ValueError, match="Tanque"):
        simulate_dungeon(db, no_tank, "camera_cartografica", "normal", seed=4)

    no_dps = [
        make_level_five_hero(db, 6170, "no_dps_tank", "NoDpsTank", "bastion"),
        make_level_five_hero(db, 6171, "no_dps_heal1", "NoDpsHeal1", "luminar"),
        make_level_five_hero(db, 6172, "no_dps_heal2", "NoDpsHeal2", "guardaverde"),
        make_level_five_hero(db, 6173, "no_dps_support1", "NoDpsSupport1", "tempestario"),
        make_level_five_hero(db, 6174, "no_dps_support2", "NoDpsSupport2", "vinculador"),
    ]
    result = simulate_dungeon(db, no_dps, "camera_cartografica", "normal", seed=5)
    assert result["party_size"] == 5
    assert result["party_roles"]["tank"] >= 1
    assert result["party_roles"]["healer"] >= 1
    assert result["party_roles"]["damage"] == 0
    assert result["damage_modifier"] == 0.62

    one_dps = [
        make_level_five_hero(db, 6175, "one_dps_tank", "OneDpsTank", "bastion"),
        make_level_five_hero(db, 6176, "one_dps_heal", "OneDpsHeal", "luminar"),
        make_level_five_hero(db, 6177, "one_dps_damage", "OneDpsDamage", "rastreador"),
        make_level_five_hero(db, 6178, "one_dps_support1", "OneDpsSupport1", "tempestario"),
        make_level_five_hero(db, 6179, "one_dps_support2", "OneDpsSupport2", "vinculador"),
    ]
    one_dps_result = simulate_dungeon(
        db, one_dps, "camera_cartografica", "normal", seed=5
    )
    assert one_dps_result["party_roles"]["damage"] == 1
    assert one_dps_result["damage_modifier"] == 0.82


def test_healer_contributes_party_healing_during_dungeon(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "dungeon-party-healing.sqlite3")
    db.initialize()
    heroes = [
        make_level_five_hero(db, 6180, "healing_tank", "HealingTank", "bastion"),
        make_level_five_hero(db, 6181, "healing_healer", "HealingHealer", "luminar"),
        make_level_five_hero(db, 6182, "healing_dps1", "HealingDps1", "rastreador"),
        make_level_five_hero(db, 6183, "healing_dps2", "HealingDps2", "duelista"),
        make_level_five_hero(db, 6184, "healing_dps3", "HealingDps3", "arcanista"),
    ]
    with db.connection() as conn:
        conn.execute(
            "UPDATE character_stats SET hp=60 WHERE character_id=?",
            (heroes[0],),
        )
    result = simulate_dungeon(db, heroes, "camera_cartografica", "normal", seed=6)
    tank_reward = next(row for row in result["rewards"] if row["character_id"] == heroes[0])
    healer_reward = next(row for row in result["rewards"] if row["character_id"] == heroes[1])
    damage_rewards = [row for row in result["rewards"] if row["character_id"] != heroes[0]]
    assert tank_reward["damage_taken"] > 0
    assert all(row["damage_taken"] == 0 for row in damage_rewards)
    assert healer_reward["healing_done"] > 0


def test_expedition_talents_change_the_simulation_profile(tmp_path):
    from database import GameDatabase
    from talent_data import get_class_talents

    db = GameDatabase(tmp_path / "dungeon-talents.sqlite3")
    db.initialize()
    hero = make_level_five_hero(db, 6201, "dungeon_talent", "DungeonTalent")
    # El primer talento de expedición del Bastión mejora la supervivencia.
    talent = get_class_talents("bastion", "expedition")[0]
    with db.connection() as conn:
        conn.execute(
            """INSERT INTO character_talents(character_id,branch_id,talent_id,rank)
               VALUES(?,'expedition',?,5)""",
            (hero, talent["id"]),
        )
    character = db.get_character(hero, 6201)
    profile = _profile_for_expedition(db, character)
    assert profile["defense"] > 8
    assert profile["expedition_effects"]["expedition_survival_pct"] > 0


def test_dungeon_run_rewards_are_persisted_and_claimed_once(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "dungeon-claim.sqlite3")
    db.initialize()
    heroes = [
        make_level_five_hero(db, 6301, "dungeon_leader", "DungeonLeader", "bastion"),
        make_level_five_hero(db, 6302, "dungeon_member", "DungeonMember", "luminar"),
        make_level_five_hero(db, 6303, "dungeon_dps1", "DungeonDpsOne", "rastreador"),
        make_level_five_hero(db, 6304, "dungeon_dps2", "DungeonDpsTwo", "duelista"),
        make_level_five_hero(db, 6305, "dungeon_dps3", "DungeonDpsThree", "arcanista"),
    ]
    leader = heroes[0]
    group_id = create_group(db, leader)
    # Simula cuatro invitaciones ya aceptadas, conservando el rol principal de cada clase.
    with db.connection() as conn:
        for member, role in zip(heroes[1:], ("healer", "damage", "damage", "damage")):
            conn.execute(
                "INSERT INTO game_group_members(group_id,character_id,role) VALUES(?,?,?)",
                (group_id, member, role),
            )
    result = simulate_dungeon(
        db, heroes, "camera_cartografica", "normal", seed=123
    )
    run_id = save_dungeon_run(
        db, group_id, "camera_cartografica", "normal", 123, result
    )
    assert run_id is not None
    assert len(unclaimed_dungeon_rewards(db, leader)) == 1
    reward = claim_dungeon_rewards(db, run_id, leader)
    assert reward is not None
    assert claim_dungeon_rewards(db, run_id, leader) is None
    assert unclaimed_dungeon_rewards(db, leader) == []
    assert db.get_character(leader, 6301)["xp"] >= 0
    assert db.get_character_stats(leader)["hp"] == reward["hp_remaining"]


def test_referral_rejects_accounts_that_already_reached_level_five(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "referral-late.sqlite3")
    db.initialize()
    make_hero(db, 7001, "ref_owner", "ReferralOwner")
    make_level_five_hero(db, 7002, "ref_old", "ReferralOld")
    code = get_referral_code(db, 7001)
    assert register_referral(db, 7002, code) == "too_late"


def test_disbanding_a_group_releases_every_member_for_new_groups(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "group-disband.sqlite3")
    db.initialize()
    leader = make_hero(db, 7101, "group_lead", "GroupLead")
    member = make_hero(db, 7102, "group_member", "GroupMember")
    group_id = create_group(db, leader)
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_group_members(group_id,character_id) VALUES(?,?)",
            (group_id, member),
        )
    assert leave_group(db, leader) is True
    new_group_id = create_group(db, member)
    assert new_group_id is not None
    assert get_group_for_character(db, member)["id"] == new_group_id


def test_dungeon_progress_rewards_full_four_then_half_per_day(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "dungeon-daily-limit.sqlite3")
    db.initialize()
    characters = [
        make_level_five_hero(db, 7201 + index, f"daily_dungeon_{index}", f"DailyDungeon{index}")
        for index in range(3)
    ]
    group_id = create_group(db, characters[0])
    with db.connection() as conn:
        for character_id in characters[1:]:
            conn.execute(
                "INSERT INTO game_group_members(group_id,character_id) VALUES(?,?)",
                (group_id, character_id),
            )
    result = {
        "success": True,
        "rewards": [
            {
                "character_id": character_id, "role": "damage", "hp_remaining": 100,
                "xp": 100, "gold": 50, "item_id": None,
            }
            for character_id in characters
        ],
    }
    run_ids = []
    for _ in range(6):
        run_id = save_dungeon_run(
            db, group_id, "camera_cartografica", "normal", 991, result
        )
        assert run_id is not None
        run_ids.append(run_id)
        with db.connection() as conn:
            conn.execute(
                "UPDATE dungeon_runs SET started_at=datetime('now','-6 minutes') WHERE id=?",
                (run_id,),
            )
    for character_id in characters:
        pending = unclaimed_dungeon_rewards(db, character_id)
        assert [row["xp_reward"] for row in pending] == [50, 50, 100, 100, 100, 100]
        assert [row["gold_reward"] for row in pending] == [25, 25, 50, 50, 50, 50]


def test_guild_invitation_requires_friendship_and_character_owner(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-invites.sqlite3")
    db.initialize()
    leader = make_hero(db, 8101, "guild_leader", "GuildLeader")
    guest = make_hero(db, 8102, "guild_guest", "GuildGuest")
    guild_id = create_guild(db, leader, "Los Guardianes")
    assert guild_id is not None
    assert invite_guild_friend(db, leader, 8102) == "not_friend"
    assert request_friend(db, 8101, "guild_guest") == "sent"
    assert request_friend(db, 8102, "guild_leader") == "accepted"
    assert invite_guild_friend(db, guest, 8101) == "not_officer"
    assert invite_guild_friend(db, leader, 8102) == "sent"
    assert [row["guild_id"] for row in incoming_guild_invites(db, 8102)] == [guild_id]
    assert accept_guild_invite(db, 9999, guest, guild_id) is False
    assert accept_guild_invite(db, 8102, guest, guild_id) is True
    guild = get_guild_for_character(db, leader)
    assert guild["name"] == "Los Guardianes"
    assert {row["id"] for row in guild["members"]} == {leader, guest}


def test_public_guild_directory_search_and_join_checks_ownership_and_account(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-directory.sqlite3")
    db.initialize()
    leader = make_hero(db, 8151, "directory_leader", "DirectoryLeader")
    guest = make_hero(db, 8152, "directory_guest", "DirectoryGuest")
    guest_alt = db.create_character(8152, "DirectoryGuestAlt", "pacto", "auralis", "bastion")
    outsider = make_hero(db, 8153, "directory_outsider", "DirectoryOutsider")
    guild_id = create_guild(db, leader, "Los Caminantes")

    found = list_public_guilds(db, query="caminantes")
    assert [row["id"] for row in found] == [guild_id]
    assert found[0]["member_count"] == 1
    assert list_public_guilds(db, query="no existe") == []

    assert join_public_guild(db, 8152, outsider, guild_id) == "not_owner"
    assert join_public_guild(db, 8152, guest, guild_id) == "joined"
    assert get_guild_for_character(db, guest)["id"] == guild_id
    assert join_public_guild(db, 8152, guest_alt, guild_id) == "already_in_guild"


def test_public_guild_directory_excludes_full_and_closed_guilds(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-directory-capacity.sqlite3")
    db.initialize()
    leader = make_hero(db, 8160, "directory_full_leader", "DirectoryFullLeader")
    guild_id = create_guild(db, leader, "Llenos")
    members = [
        make_hero(db, 8161 + index, f"directory_member_{index}", f"DirectoryMember{index}")
        for index in range(29)
    ]
    with db.connection() as conn:
        conn.executemany(
            "INSERT INTO game_guild_members(guild_id,character_id) VALUES(?,?)",
            [(guild_id, member) for member in members],
        )
    assert list_public_guilds(db) == []
    with db.connection() as conn:
        conn.execute("UPDATE game_guilds SET status='closed' WHERE id=?", (guild_id,))
    assert list_public_guilds(db) == []


def test_guild_leader_exit_transfers_leadership_and_last_member_closes(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-leadership.sqlite3")
    db.initialize()
    leader = make_hero(db, 8201, "guild_old", "GuildOld")
    member = make_hero(db, 8202, "guild_new", "GuildNew")
    guild_id = create_guild(db, leader, "La Orden")
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, member),
        )
    assert leave_guild(db, leader) == "leadership_transferred"
    guild = get_guild_for_character(db, member)
    assert guild["leader_character_id"] == member
    assert guild["member_role"] == "leader"
    assert leave_guild(db, member) == "disbanded"
    assert get_guild_for_character(db, member) is None


def test_guild_chat_is_private_to_members_and_rate_limited(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-chat.sqlite3")
    db.initialize()
    leader = make_hero(db, 8301, "guild_chat_a", "ChatA")
    member = make_hero(db, 8302, "guild_chat_b", "ChatB")
    outsider = make_hero(db, 8303, "guild_chat_c", "ChatC")
    guild_id = create_guild(db, leader, "Chat Guild")
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, member),
        )
    first = post_guild_message(db, leader, 8301, "Hola, equipo")
    assert first and first["recipients"] == [8302]
    assert post_guild_message(db, outsider, 8303, "No estoy dentro") is None
    for index in range(4):
        assert post_guild_message(db, leader, 8301, f"Mensaje {index}") is not None
    assert post_guild_message(db, leader, 8301, "Sexto mensaje") == {"error": "rate_limited"}
    assert len(recent_guild_messages(db, member, 10)) == 5
    assert recent_guild_messages(db, outsider, 10) == []


def test_guild_name_limits_and_duplicate_names_are_enforced(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-name.sqlite3")
    db.initialize()
    one = make_hero(db, 8401, "guild_name_a", "GuildNameA")
    two = make_hero(db, 8402, "guild_name_b", "GuildNameB")
    assert create_guild(db, one, "ab") is None
    assert create_guild(db, one, "Gremio Válido") is not None
    assert create_guild(db, two, "gremio válido") is None


def test_guild_roles_and_kick_permissions_are_enforced(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-permissions.sqlite3")
    db.initialize()
    leader = make_hero(db, 8501, "guild_perm_leader", "GuildPermLeader")
    officer = make_hero(db, 8502, "guild_perm_officer", "GuildPermOfficer")
    member = make_hero(db, 8503, "guild_perm_member", "GuildPermMember")
    outsider = make_hero(db, 8504, "guild_perm_outsider", "GuildPermOutsider")
    guild_id = create_guild(db, leader, "Permisos")
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, officer),
        )
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, member),
        )
    assert set_guild_member_role(db, member, officer, "officer") == "not_leader"
    assert set_guild_member_role(db, leader, officer, "officer") == "updated"
    assert kick_guild_member(db, officer, member) == "removed"
    assert kick_guild_member(db, officer, outsider) == "not_same_guild"
    assert set_guild_member_role(db, leader, leader, "member") == "self"
    assert set_guild_member_role(db, leader, officer, "leader") == "invalid_role"
    assert get_guild_for_character(db, member) is None
    assert get_guild_for_character(db, outsider) is None


def test_guild_limit_is_thirty_members(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-cap.sqlite3")
    db.initialize()
    leader = make_hero(db, 8600, "guild_cap_leader", "GuildCapLeader")
    guild_id = create_guild(db, leader, "Treinta")
    members = [
        make_hero(db, 8601 + index, f"guild_cap_{index}", f"GuildCap{index}")
        for index in range(29)
    ]
    with db.connection() as conn:
        conn.executemany(
            "INSERT INTO game_guild_members(guild_id,character_id) VALUES(?,?)",
            [(guild_id, member) for member in members],
        )
    extra = make_hero(db, 8700, "guild_cap_extra", "GuildCapExtra")
    assert invite_guild_friend(db, leader, 8700) == "not_friend"
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO friendships(user_low,user_high,requested_by,status) VALUES(?,?,?,'accepted')",
            (8600, 8700, 8600),
        )
    assert invite_guild_friend(db, leader, 8700) == "full"


def test_group_chat_and_role_are_limited_to_current_members(tmp_path):
    from database import GameDatabase

    db = GameDatabase(tmp_path / "group-chat.sqlite3")
    db.initialize()
    leader = make_hero(db, 8801, "group_chat_lead", "GroupChatLead")
    member = make_hero(db, 8802, "group_chat_member", "GroupChatMember", "luminar")
    outsider = make_hero(db, 8803, "group_chat_outsider", "GroupChatOutsider")
    group_id = create_group(db, leader)
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_group_members(group_id,character_id) VALUES(?,?)",
            (group_id, member),
        )
    assert set_group_role(db, member, "healer") is True
    assert set_group_role(db, leader, "healer") is False  # Bastión no puede cubrir sanación.
    assert set_group_role(db, outsider, "tank") is False
    first = post_group_message(db, leader, 8801, "Listos para la mazmorra")
    assert first and first["recipients"] == [8802]
    assert post_group_message(db, outsider, 8803, "Intruso") is None
    assert recent_group_messages(db, member, 10)[0]["message"] == "Listos para la mazmorra"
    assert recent_group_messages(db, outsider, 10) == []


def test_community_events_are_level_gated_capacity_limited_and_owner_checked(tmp_path):
    from community_systems import (
        create_community_event, join_community_event, list_community_events,
        close_community_event,
    )
    from database import GameDatabase

    db = GameDatabase(tmp_path / "community-events.sqlite3")
    db.initialize()
    low = make_hero(db, 9901, "event_low", "EventLow")
    high = make_hero(db, 9902, "event_high", "EventHigh")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=8 WHERE id=?", (high,))
    event_id = create_community_event(
        db, 9901, "Asalto de prueba", "Encuentro cooperativo",
        "2027-01-20T20:00:00-05:00", 5, 20, 1,
    )
    assert event_id is not None
    assert join_community_event(db, 9901, low, event_id) == "level"
    assert join_community_event(db, 9902, high, event_id) == "joined"
    assert join_community_event(db, 9902, high, event_id) == "already_joined"
    extra = make_hero(db, 9903, "event_extra", "EventExtra")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=8 WHERE id=?", (extra,))
    assert join_community_event(db, 9903, extra, event_id) == "full"
    assert join_community_event(db, 9901, low, event_id) == "level"
    listed = list_community_events(db)
    assert listed[0]["id"] == event_id
    assert listed[0]["participant_count"] == 1
    assert close_community_event(db, event_id, 9901) is True
    assert close_community_event(db, event_id, 9901) is False
    assert join_community_event(db, 9902, high, event_id) == "not_available"


def test_community_event_rejects_invalid_timezone_level_and_capacity(tmp_path):
    from community_systems import create_community_event
    from database import GameDatabase

    db = GameDatabase(tmp_path / "community-events-invalid.sqlite3")
    db.initialize()
    make_hero(db, 9911, "event_admin", "EventAdmin")
    assert create_community_event(db, 9911, "Ok", "", "2027-01-20T20:00:00", 1, 20, 10) is None
    assert create_community_event(db, 9911, "Evento válido", "", "2027-01-20T20:00:00Z", 20, 1, 10) is None
    assert create_community_event(db, 9911, "Evento válido", "", "2027-01-20T20:00:00Z", 1, 20, 501) is None


def test_npc_market_buys_any_inventory_item_and_respects_daily_limit(tmp_path):
    from community_systems import (
        NPC_DAILY_UNIT_LIMIT, MARKET_NPC_MERCHANTS, get_npc_orders, npc_base_quote,
        npc_unit_price, sell_to_npc,
    )
    from item_data import ITEMS
    from database import GameDatabase

    db = GameDatabase(tmp_path / "npc-market.sqlite3")
    db.initialize()
    hero = make_hero(db, 7101, "npc_buyer", "NpcBuyer")
    set_gold(db, hero, 0)
    item_id = "rusty_sword"
    assert db.add_item(hero, item_id, 200)
    quote = npc_base_quote(item_id)
    assert quote and quote["unit_price"] > 0
    for npc_id in MARKET_NPC_MERCHANTS:
        assert npc_unit_price(item_id, npc_id) > 0

    order = get_npc_orders(db, 12)[0]
    assert db.add_item(hero, order["item_id"], order["remaining"])
    before_gold = db.get_character(hero, 7101)["gold"]
    result = sell_to_npc(
        db, hero, order["item_id"], order["remaining"],
        order["npc_id"], order["order_id"],
    )
    assert isinstance(result, dict)
    assert result["total"] == result["unit_price"] * result["quantity"]
    assert result["unit_price"] >= order["unit_price"]
    after = db.get_character(hero, 7101)["gold"]
    assert after == before_gold + result["total"]

    with db.connection() as conn:
        conn.execute("DELETE FROM market_npc_sales")
    # Límite diario por personaje.
    assert sell_to_npc(db, hero, item_id, NPC_DAILY_UNIT_LIMIT, "armera") is not None
    assert sell_to_npc(db, hero, item_id, 1, "armera") == "daily_limit"

    bound_id = next(k for k, v in ITEMS.items() if v.get("bound_to_crafter"))
    assert db.add_item(hero, bound_id, 1)
    assert sell_to_npc(db, hero, bound_id, 1, "armera") == "bound_item"
    assert sell_to_npc(db, hero, "no_existe", 1, "armera") == "invalid_item"
    assert sell_to_npc(db, hero, item_id, 0, "armera") == "invalid_quantity"


def test_guild_levels_bank_withdraw_permissions_and_notice(tmp_path):
    from community_systems import (
        create_guild, get_guild_bank, get_guild_for_character,
        guild_contribute_gold, guild_contribute_item, guild_member_limit,
        guild_withdraw_gold, guild_withdraw_item, set_guild_notice,
    )
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-bank.sqlite3")
    db.initialize()
    leader = make_hero(db, 7201, "guild_leader", "GuildLeader")
    member = make_hero(db, 7202, "guild_member", "GuildMember")
    guild_id = create_guild(db, leader, "BancoSeguro")
    assert guild_id
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, member),
        )
    set_gold(db, leader, 5000)
    set_gold(db, member, 100)
    assert guild_member_limit(1) == 30
    assert guild_member_limit(2) == 35

    donated = guild_contribute_gold(db, leader, 1200)
    assert isinstance(donated, dict)
    assert donated["xp_gained"] == 120
    assert donated["guild"]["level"] == 2
    assert donated["guild"]["level_up"] is True
    assert get_guild_for_character(db, leader)["level"] == 2

    assert guild_contribute_gold(db, member, 5) == "invalid_amount"
    assert guild_contribute_gold(db, member, 500) == "insufficient_gold"
    assert db.add_item(member, "rusty_sword", 3)
    item_donation = guild_contribute_item(db, member, "rusty_sword", 2)
    assert isinstance(item_donation, dict) and item_donation["xp_gained"] >= 1
    bank = get_guild_bank(db, guild_id)
    assert bank["gold"] == 1200
    assert bank["items"] == [{"item_id": "rusty_sword", "quantity": 2}]

    assert guild_withdraw_gold(db, member, 10) == "no_permission"
    assert guild_withdraw_item(db, member, "rusty_sword", 1) == "no_permission"
    withdrawn = guild_withdraw_gold(db, leader, 200)
    assert isinstance(withdrawn, dict) and withdrawn["bank_gold"] == 1000
    taken = guild_withdraw_item(db, leader, "rusty_sword", 1)
    assert isinstance(taken, dict)
    assert get_guild_bank(db, guild_id)["items"] == [{"item_id": "rusty_sword", "quantity": 1}]

    assert set_guild_notice(db, member, "Hola") == "no_permission"
    assert set_guild_notice(db, leader, "  Reunion   el viernes  ") == "updated"
    assert get_guild_for_character(db, member)["notice"] == "Reunion el viernes"


def test_guild_donation_event_completes_rewards_members_and_caps_active_events(tmp_path):
    from community_systems import (
        cancel_guild_event, create_guild, create_guild_event, get_guild_bank,
        guild_contribute_gold, join_guild_event, list_guild_events,
    )
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-events.sqlite3")
    db.initialize()
    leader = make_hero(db, 7301, "event_leader", "EventLeader")
    member = make_hero(db, 7302, "event_member", "EventMember")
    outsider = make_hero(db, 7303, "event_out", "EventOut")
    guild_id = create_guild(db, leader, "EventoCero")
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, member),
        )
    set_gold(db, leader, 2000)
    set_gold(db, member, 2000)
    set_gold(db, outsider, 2000)

    assert create_guild_event(db, member, "Sin permiso", "", "donation", 200, 24) == "no_permission"
    event_id = create_guild_event(db, leader, "Cofre comun", "Llenemos el cofre", "donation", 200, 24)
    assert isinstance(event_id, int)
    assert create_guild_event(db, leader, "Cofre 2", "", "donation", 5000, 24) is not None
    assert create_guild_event(db, leader, "Cofre 3", "", "donation", 5000, 24) is not None
    assert create_guild_event(db, leader, "Cofre 4", "", "donation", 5000, 24) == "too_many_active"

    assert join_guild_event(db, member, event_id) == "joined"
    assert join_guild_event(db, member, event_id) == "already_joined"
    assert join_guild_event(db, outsider, event_id) == "not_member"
    assert join_guild_event(db, leader, event_id) == "joined"

    member_before = db.get_character(member, 7302)["gold"]
    leader_before = db.get_character(leader, 7301)["gold"]
    first = guild_contribute_gold(db, leader, 100)
    assert isinstance(first, dict) and first["completed_events"] == []
    second = guild_contribute_gold(db, member, 100)
    assert isinstance(second, dict)
    assert len(second["completed_events"]) == 1
    completed = second["completed_events"][0]
    assert completed["event_id"] == event_id
    assert completed["participants"] == 2
    assert completed["reward_gold_each"] == 25
    assert db.get_character(member, 7302)["gold"] == member_before - 100 + 25
    assert db.get_character(leader, 7301)["gold"] == leader_before - 100 + 25
    assert get_guild_bank(db, guild_id)["gold"] == 200

    events = list_guild_events(db, guild_id, member, 10)
    target = next(e for e in events if e["id"] == event_id)
    assert target["status"] == "completed" and target["rewarded_count"] == 2
    assert join_guild_event(db, leader, event_id) == "not_available"
    active_id = next(e["id"] for e in events if e["status"] == "active")
    assert cancel_guild_event(db, member, active_id) == "no_permission"
    assert cancel_guild_event(db, leader, active_id) == "cancelled"


def test_guild_dungeon_event_advances_on_completed_dungeon_run(tmp_path):
    from community_systems import (
        create_guild, create_guild_event, create_group, get_guild_for_character,
        list_guild_events, save_dungeon_run,
    )
    from database import GameDatabase

    db = GameDatabase(tmp_path / "guild-dungeon.sqlite3")
    db.initialize()
    leader = make_level_five_hero(db, 7401, "dng_leader", "DngLeader")
    member = make_level_five_hero(db, 7402, "dng_member", "DngMember")
    guild_id = create_guild(db, leader, "Expedicionarios")
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_guild_members(guild_id,character_id,role) VALUES(?,?,'member')",
            (guild_id, member),
        )
    group_id = create_group(db, leader)
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO game_group_members(group_id,character_id,role) VALUES(?,?,'healer')",
            (group_id, member),
        )
    event_id = create_guild_event(db, leader, "Mazmorra semanal", "", "dungeon", 2, 48)
    assert isinstance(event_id, int)
    with db.connection() as conn:
        xp_before = int(conn.execute(
            "SELECT xp FROM game_guilds WHERE id=?", (guild_id,)
        ).fetchone()["xp"])
    result = {
        "success": True,
        "rewards": [
            {"character_id": leader, "xp": 10, "gold": 10, "hp_remaining": 40, "item_id": None},
            {"character_id": member, "xp": 10, "gold": 10, "hp_remaining": 40, "item_id": None},
        ],
    }
    run_id = save_dungeon_run(db, group_id, "camera_cartografica", "normal", 7, result)
    assert run_id is not None
    guild = get_guild_for_character(db, leader)
    assert guild["xp"] == xp_before + 60
    events = list_guild_events(db, guild_id, leader, 5)
    assert events[0]["goal_progress"] == 2
    assert events[0]["status"] == "completed"
