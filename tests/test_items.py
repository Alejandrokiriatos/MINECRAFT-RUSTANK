from database import GameDatabase

def make_character(db, user_id=500):
    db.upsert_user(user_id, "tester", "Tester")
    return db.create_character(user_id, f"Hero{user_id}", "pacto", "auralis", "bastion")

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
