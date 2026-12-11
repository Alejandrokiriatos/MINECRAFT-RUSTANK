from database import GameDatabase

def make_character(db, user_id=500):
    db.upsert_user(user_id, "tester", "Tester")
    character_id = db.create_character(
        user_id, f"Hero{user_id}", "pacto", "auralis", "bastion"
    )
    # Estos tests aíslan las operaciones de inventario y comienzan con la bolsa vacía.
    with db.connection() as conn:
        conn.execute("DELETE FROM inventory WHERE character_id=?", (character_id,))
    return character_id

def test_inventory_equip_replace_and_unequip(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    cid = make_character(db)
    assert db.add_item(cid, "rusty_sword")
    assert db.add_item(cid, "aster_blade")
    assert db.equip_item(cid, "rusty_sword", "weapon", 1)
    assert db.get_equipment(cid) == [{"slot": "weapon", "item_id": "rusty_sword"}]
    assert db.equip_item(cid, "aster_blade", "weapon", 8) is False
    assert db.get_items(cid)[0]["item_id"] == "aster_blade"
    assert db.unequip_item(cid, "weapon")
    assert {x["item_id"] for x in db.get_items(cid)} == {"rusty_sword", "aster_blade"}

def test_bank_moves_are_atomic_and_persistent(tmp_path):
    db = GameDatabase(tmp_path / "game.sqlite3")
    db.initialize()
    cid = make_character(db, 501)
    db.add_item(cid, "copper_ring", 3)
    assert db.move_item(cid, "copper_ring", 2, True)
    assert db.get_items(cid)[0]["quantity"] == 1
    assert db.get_items(cid, "bank_storage")[0]["quantity"] == 2
    assert not db.move_item(cid, "copper_ring", 2, True)
    assert db.move_item(cid, "copper_ring", 1, False)
    assert db.get_items(cid)[0]["quantity"] == 2


def test_starter_kit_has_one_class_weapon_and_complete_basic_gear():
    from item_data import STARTER_WEAPON_BY_CLASS, get_starter_items_for_class

    assert set(STARTER_WEAPON_BY_CLASS) == {
        "bastion", "juramentado", "rastreador", "duelista", "luminar",
        "tempestario", "arcanista", "vinculador", "guardaverde", "sepulcral",
    }
    for class_id, weapon_id in STARTER_WEAPON_BY_CLASS.items():
        kit = get_starter_items_for_class(class_id)
        assert len(kit) == 9
        assert kit[0] == weapon_id
        assert len(kit) == len(set(kit))


def test_character_creation_grants_starter_kit_once(tmp_path):
    db = GameDatabase(tmp_path / "starter-kit.sqlite3")
    db.initialize()
    db.upsert_user(550, "starter", "Starter")
    cid = db.create_character(550, "StarterHero", "pacto", "auralis", "bastion")

    inventory = {row["item_id"]: row["quantity"] for row in db.get_items(cid)}
    assert len(inventory) == 9
    assert inventory["rusty_sword"] == 1
    assert inventory["traveler_hood"] == 1
    assert inventory["patched_vest"] == 1
    assert "oak_staff" not in inventory
    assert "hunter_bow" not in inventory
