from concurrent.futures import ThreadPoolExecutor

from community_systems import (
    accept_friend,
    accept_group_invite,
    apply_referral_milestone,
    buy_market_listing,
    cancel_market_listing,
    create_group,
    create_market_listing,
    get_group_for_character,
    get_market_listings,
    get_referral_code,
    incoming_friend_requests,
    invite_group_friend,
    list_friends,
    register_referral,
    request_friend,
)


def make_hero(db, telegram_id, username, name):
    db.upsert_user(telegram_id, username, name)
    return db.create_character(telegram_id, name, "pacto", "auralis", "bastion")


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
    assert db.get_items(seller) == [{"item_id": "aster_blade", "quantity": 1}]
