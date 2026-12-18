from concurrent.futures import ThreadPoolExecutor

from database import GameDatabase
from item_data import ITEMS
from keyboards import inventory_keyboard
from handlers import _show_bag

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



def test_show_bag_displays_direct_stat_comparison_against_equipped_slot(tmp_path):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    db = GameDatabase(tmp_path / "inventory-stat-comparison.sqlite3")
    db.initialize()
    cid = make_character(db, 559)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=8 WHERE id=?", (cid,))

    assert db.add_item(cid, "rusty_sword")
    assert db.add_item(cid, "patched_vest")
    assert db.equip_item(cid, "rusty_sword", "weapon", 1)
    assert db.equip_item(cid, "patched_vest", "chest", 1)
    assert db.add_item(cid, "aster_blade")
    assert db.add_item(cid, "beetle_shell_vest")

    message = SimpleNamespace(edit_text=AsyncMock())
    asyncio.run(_show_bag(message, db, cid, edit=True))

    rendered = message.edit_text.await_args.args[0]
    assert "Pulsa el botón 🔎 de una pieza para inspeccionarla" in rendered
    assert "Filo de Aster" in rendered
    assert "Frente a Espada de guardia gastada: ⚔️ +7 · 🛡️ +1" in rendered
    assert "Chaleco de caparazón" in rendered
    assert "Frente a Jubón de viaje remendado: ⚔️ +0 · 🛡️ +2" in rendered


def test_inventory_keyboard_pages_all_items_without_hiding_later_objects():
    item_ids = list(ITEMS.keys())[:27]

    first = [
        button.callback_data
        for row in inventory_keyboard(500, item_ids, page=0).inline_keyboard
        for button in row
    ]
    second = [
        button.callback_data
        for row in inventory_keyboard(500, item_ids, page=1).inline_keyboard
        for button in row
    ]
    third = [
        button.callback_data
        for row in inventory_keyboard(500, item_ids, page=2).inline_keyboard
        for button in row
    ]

    assert f"item:inspect:500:0:{item_ids[0]}" in first
    assert f"item:inspect:500:0:{item_ids[11]}" in first
    assert f"item:inspect:500:0:{item_ids[12]}" not in first
    assert "item:page:500:1" in first

    assert f"item:inspect:500:1:{item_ids[12]}" in second
    assert f"item:inspect:500:1:{item_ids[23]}" in second
    assert "item:page:500:0" in second
    assert "item:page:500:2" in second

    assert f"item:inspect:500:2:{item_ids[24]}" in third
    assert f"item:inspect:500:2:{item_ids[26]}" in third
    assert "item:page:500:1" in third


def test_show_bag_renders_only_selected_inventory_page(tmp_path):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    import asyncio

    db = GameDatabase(tmp_path / "inventory-pages.sqlite3")
    db.initialize()
    cid = make_character(db)
    item_ids = list(ITEMS.keys())[:15]
    for item_id in item_ids:
        assert db.add_item(cid, item_id)

    message = SimpleNamespace(edit_text=AsyncMock())
    asyncio.run(_show_bag(message, db, cid, page=1, edit=True))

    rendered_text = message.edit_text.await_args.args[0]
    markup = message.edit_text.await_args.kwargs["reply_markup"]
    ordered_ids = sorted(item_ids)
    assert "Página 2/2" in rendered_text
    assert ITEMS[ordered_ids[12]]["name"] in rendered_text
    assert ITEMS[ordered_ids[14]]["name"] in rendered_text
    assert ITEMS[ordered_ids[0]]["name"] not in rendered_text
    actions = [
        button.callback_data
        for row in markup.inline_keyboard
        for button in row
    ]
    assert f"item:inspect:{cid}:1:{ordered_ids[12]}" in actions
    assert f"item:page:{cid}:0" in actions



def test_equipment_database_rejects_wrong_slot_and_spoofed_required_level(tmp_path):
    db = GameDatabase(tmp_path / "equipment-validation.sqlite3")
    db.initialize()
    cid = make_character(db, 660)
    assert db.add_item(cid, "rusty_sword")
    assert db.add_item(cid, "aster_blade")

    # La espada no se puede guardar en el espacio de casco.
    assert not db.equip_item(cid, "rusty_sword", "head", 1)
    assert db.get_equipment(cid) == []
    assert {"item_id": "rusty_sword", "quantity": 1} in db.get_items(cid)

    # El nivel requerido se lee del catálogo: no se puede rebajar pasando 1.
    assert not db.equip_item(cid, "aster_blade", "weapon", 1)
    assert {"item_id": "aster_blade", "quantity": 1} in db.get_items(cid)


def test_inventory_rejects_unknown_item_ids(tmp_path):
    db = GameDatabase(tmp_path / "unknown-item.sqlite3")
    db.initialize()
    cid = make_character(db, 661)

    assert not db.add_item(cid, "item_that_does_not_exist")
    assert db.get_items(cid) == []



def test_bank_moves_are_atomic_under_repeated_concurrent_callbacks(tmp_path):
    db = GameDatabase(tmp_path / "bank-concurrency.sqlite3")
    db.initialize()
    cid = make_character(db, 670)
    assert db.add_item(cid, "rusty_sword", 1)

    def deposit():
        return db.move_item(cid, "rusty_sword", 1, True)

    with ThreadPoolExecutor(max_workers=8) as executor:
        deposit_results = list(executor.map(lambda _: deposit(), range(8)))

    assert sum(deposit_results) == 1
    assert db.get_items(cid) == []
    assert db.get_items(cid, "bank_storage") == [
        {"item_id": "rusty_sword", "quantity": 1}
    ]

    def withdraw():
        return db.move_item(cid, "rusty_sword", 1, False)

    with ThreadPoolExecutor(max_workers=8) as executor:
        withdraw_results = list(executor.map(lambda _: withdraw(), range(8)))

    assert sum(withdraw_results) == 1
    assert db.get_items(cid) == [{"item_id": "rusty_sword", "quantity": 1}]
    assert db.get_items(cid, "bank_storage") == []


def test_every_catalog_item_has_valid_equipment_data_and_reference_price():
    from item_data import SLOTS

    from profession_data import PROFESSION_ITEMS
    assert len(ITEMS) == 129 + len(PROFESSION_ITEMS)
    assert all(int(item.get("price", 0)) > 0 for item in ITEMS.values())
    # Equipo con ranura; materiales y consumibles de profesiones sin ranura.
    assert all(item.get("slot") in SLOTS or item.get("kind") in
               ("material", "consumable") for item in ITEMS.values())
    assert all(int(item.get("level", 0)) >= 1 for item in ITEMS.values())
    assert all(
        int(item.get("attack", -1)) >= 0 and int(item.get("defense", -1)) >= 0
        for item in ITEMS.values()
    )


def test_item_inspection_compares_equipped_slot_and_predicted_combat_totals(tmp_path):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from combat_engine import player_profile
    from handlers import item_inspection_callback

    db = GameDatabase(tmp_path / "item-inspection.sqlite3")
    db.initialize()
    cid = make_character(db, 680)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=8 WHERE id=?", (cid,))

    assert db.add_item(cid, "rusty_sword")
    assert db.add_item(cid, "aster_blade")
    assert db.equip_item(cid, "rusty_sword", "weapon", 1)
    before = player_profile(db, db.get_character(cid, 680))

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"item:inspect:{cid}:0:aster_blade",
        from_user=SimpleNamespace(id=680),
        message=message,
        answer=AsyncMock(),
    )
    asyncio.run(item_inspection_callback(callback, db))

    rendered = message.edit_text.await_args.args[0]
    markup = message.edit_text.await_args.kwargs["reply_markup"]
    actions = [
        button.callback_data
        for row in markup.inline_keyboard
        for button in row
    ]
    assert "Filo de Aster" in rendered
    assert "Ataque: <b>+9</b>" in rendered
    assert "Defensa: <b>+1</b>" in rendered
    assert "Espada de guardia gastada" in rendered
    assert "Cambio al sustituirlo: ataque +7 · defensa +1" in rendered
    assert f"Ataque total: <b>{before['attack'] + 7}</b>" in rendered
    assert f"Defensa total: <b>{before['defense'] + 1}</b>" in rendered
    assert f"item:equip:{cid}:0:aster_blade" in actions

    assert db.equip_item(cid, "aster_blade", "weapon", 8)
    after = player_profile(db, db.get_character(cid, 680))
    assert after["attack"] == before["attack"] + 7
    assert after["defense"] == before["defense"] + 1


def test_item_inspection_hides_equip_action_until_required_level(tmp_path):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from handlers import item_inspection_callback

    db = GameDatabase(tmp_path / "item-level-inspection.sqlite3")
    db.initialize()
    cid = make_character(db, 681)
    assert db.add_item(cid, "aster_blade")

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"item:inspect:{cid}:0:aster_blade",
        from_user=SimpleNamespace(id=681),
        message=message,
        answer=AsyncMock(),
    )
    asyncio.run(item_inspection_callback(callback, db))

    rendered = message.edit_text.await_args.args[0]
    actions = [
        button.callback_data
        for row in message.edit_text.await_args.kwargs["reply_markup"].inline_keyboard
        for button in row
    ]
    assert "Necesitas nivel 8" in rendered
    assert not any(action.startswith("item:equip:") for action in actions)
    assert f"item:page:{cid}:0" in actions


def test_equipment_screen_shows_actual_equipped_bonuses_and_combat_totals(tmp_path):
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from handlers import equipment_callback

    db = GameDatabase(tmp_path / "equipment-summary.sqlite3")
    db.initialize()
    cid = make_character(db, 682)
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=2 WHERE id=?", (cid,))
        conn.execute(
            "UPDATE character_stats SET hp=118,max_hp=118,attack=12,defense=4,growth_level=2 WHERE character_id=?",
            (cid,),
        )
    assert db.add_item(cid, "rusty_sword")
    assert db.add_item(cid, "beetle_shell_vest")
    assert db.equip_item(cid, "rusty_sword", "weapon", 1)
    assert db.equip_item(cid, "beetle_shell_vest", "chest", 2)

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"item:equipment:{cid}",
        from_user=SimpleNamespace(id=682),
        message=message,
        answer=AsyncMock(),
    )
    asyncio.run(equipment_callback(callback, db))

    rendered = message.edit_text.await_args.args[0]
    assert "Espada de guardia gastada" in rendered
    assert "Chaleco de caparazón" in rendered
    assert "Ataque total: <b>14</b> (base 12 + equipo 2)" in rendered
    assert "Defensa total: <b>8</b> (base 4 + equipo 4" in rendered
