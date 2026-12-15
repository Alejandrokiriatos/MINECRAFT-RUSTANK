import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from database import GameDatabase
import handlers
from handlers import (
    _edit_screen, _remove_name_input, _character_text, lore_callback,
    battle_ability_callback, battle_attack_callback, battle_skill_callback,
    talent_board_callback, talent_invest_callback, bank_page_callback,
)
from story import PROLOGUE
from keyboards import bank_keyboard, character_actions_keyboard, character_list_keyboard, talent_board_keyboard


def callback_data(markup):
    return [button.callback_data for row in markup.inline_keyboard for button in row]


def create_hero(db, telegram_id=760):
    db.upsert_user(telegram_id, "history_test", "History Test")
    return db.create_character(
        telegram_id, f"HistoryHero{telegram_id}", "pacto", "auralis", "bastion"
    )


def test_edit_screen_updates_existing_message_without_sending_another():
    message = SimpleNamespace(
        edit_text=AsyncMock(),
        answer=AsyncMock(),
    )

    asyncio.run(_edit_screen(message, "Pantalla actualizada", reply_markup=None))

    message.edit_text.assert_awaited_once()
    assert message.edit_text.await_args.args == ("Pantalla actualizada",)
    assert message.edit_text.await_args.kwargs["reply_markup"].inline_keyboard == []
    message.answer.assert_not_awaited()


def test_opening_world_history_does_not_delete_character_or_reset_creation_session(tmp_path):
    db = GameDatabase(tmp_path / "history.sqlite3")
    db.initialize()
    telegram_id = 761
    character_id = create_hero(db, telegram_id)

    # Incluso una sesión de creación temporal debe permanecer intacta.
    db.set_session(
        telegram_id, "name",
        faction_id="pacto", race_id="auralis", class_id="bastion",
    )
    session_before = db.get_session(telegram_id)

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"lore:show:{character_id}",
        from_user=SimpleNamespace(id=telegram_id),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(lore_callback(callback, db))

    assert db.get_character(character_id, telegram_id) is not None
    assert [entry["id"] for entry in db.list_characters(telegram_id)] == [character_id]
    assert db.get_session(telegram_id) == session_before
    message.edit_text.assert_awaited_once()
    rendered_text = message.edit_text.await_args.args[0]
    rendered_keyboard = message.edit_text.await_args.kwargs["reply_markup"]
    assert PROLOGUE in rendered_text
    assert rendered_keyboard.inline_keyboard[0][0].callback_data == f"char:{character_id}"
    assert "intro:continue" not in [
        button.callback_data
        for row in rendered_keyboard.inline_keyboard
        for button in row
    ]


def test_legacy_world_history_button_returns_to_character_list_not_creation(tmp_path):
    db = GameDatabase(tmp_path / "history-legacy.sqlite3")
    db.initialize()
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data="lore:show",
        from_user=SimpleNamespace(id=762),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(lore_callback(callback, db))

    message.edit_text.assert_awaited_once()
    markup = message.edit_text.await_args.kwargs["reply_markup"]
    assert markup.inline_keyboard[0][0].callback_data == "intro:back"


def test_empty_bank_and_equipment_screens_keep_a_return_path():
    bank_actions = [
        button.callback_data
        for row in bank_keyboard(789, []).inline_keyboard
        for button in row
    ]
    equipment_actions = [
        button.callback_data
        for row in character_actions_keyboard(789).inline_keyboard
        for button in row
    ]

    assert "item:bag:789" in bank_actions
    assert "char:789" in bank_actions
    # La pantalla sin equipo muestra el menú del personaje, desde el que se puede navegar a otra sección.
    assert "quest:board:789" in equipment_actions
    assert "item:bag:789" in equipment_actions


def test_creation_session_remembers_its_menu_message(tmp_path):
    db = GameDatabase(tmp_path / "creation-menu.sqlite3")
    db.initialize()
    telegram_id = 763
    db.upsert_user(telegram_id, "creation_test", "Creation Test")
    db.set_session(
        telegram_id, "name",
        faction_id="pacto", race_id="auralis", class_id="bastion",
    )
    db.set_session_menu_message(telegram_id, 12345, 9876)
    session = db.get_session(telegram_id)
    assert session["menu_chat_id"] == 12345
    assert session["menu_message_id"] == 9876



def test_creation_text_is_removed_to_keep_menu_from_jumping_to_latest_message():
    message = SimpleNamespace(delete=AsyncMock())

    asyncio.run(_remove_name_input(message))

    message.delete.assert_awaited_once()



def test_ability_callback_passes_character_and_ability_ids_separately(monkeypatch):
    callback = SimpleNamespace(data="battle:ability:123:bastion_wallbreak", answer=AsyncMock())
    db = object()
    action = AsyncMock()
    monkeypatch.setattr(handlers, "_handle_battle_action", action)

    asyncio.run(battle_ability_callback(callback, db))

    action.assert_awaited_once_with(
        callback, db, "bastion_wallbreak", character_id=123
    )


def test_attack_and_basic_skill_callbacks_pass_character_id_separately(monkeypatch):
    db = object()
    action = AsyncMock()
    monkeypatch.setattr(handlers, "_handle_battle_action", action)

    cases = (
        (battle_attack_callback, "battle:attack:321", "attack"),
        (battle_skill_callback, "battle:skill:654", "skill"),
    )
    for callback_handler, data, expected_action in cases:
        callback = SimpleNamespace(data=data, answer=AsyncMock())
        asyncio.run(callback_handler(callback, db))

    assert action.await_count == 2
    assert action.await_args_list[0].args[0].data == "battle:attack:321"
    assert action.await_args_list[0].args[1] is db
    assert action.await_args_list[0].args[2] == "attack"
    assert action.await_args_list[0].kwargs == {"character_id": 321}
    assert action.await_args_list[1].args[0].data == "battle:skill:654"
    assert action.await_args_list[1].args[1] is db
    assert action.await_args_list[1].args[2] == "skill"
    assert action.await_args_list[1].kwargs == {"character_id": 654}


def test_malformed_ability_callback_is_rejected_without_processing():
    callback = SimpleNamespace(data="battle:ability:123:", answer=AsyncMock())
    db = object()

    asyncio.run(battle_ability_callback(callback, db))

    callback.answer.assert_awaited_once_with("Habilidad inválida.", show_alert=True)



def test_unlocked_class_ability_executes_and_saves_the_real_battle_turn(tmp_path, monkeypatch):
    from combat_data import ENEMIES

    db = GameDatabase(tmp_path / "ability-callback.sqlite3")
    db.initialize()
    telegram_id = 990
    character_id = create_hero(db, telegram_id)
    enemy = ENEMIES["road_wolf"]
    assert db.start_battle(character_id, "road_wolf", enemy["hp"])

    monkeypatch.setattr("combat_engine.random.randint", lambda low, high: 0)
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"battle:ability:{character_id}:bastion_wallbreak",
        from_user=SimpleNamespace(id=telegram_id),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(battle_ability_callback(callback, db))

    updated_battle = db.get_battle(character_id)
    assert updated_battle["round"] == 2
    assert updated_battle["enemy_hp"] == 20
    assert updated_battle["player_hp"] == 94
    callback.answer.assert_awaited_once_with("Turno resuelto.")
    message.edit_text.assert_awaited_once()


def test_battle_ability_callback_cannot_act_for_another_users_character(tmp_path):
    from combat_data import ENEMIES

    db = GameDatabase(tmp_path / "ability-owner.sqlite3")
    db.initialize()
    owner_id = 991
    other_user_id = 992
    character_id = create_hero(db, owner_id)
    assert db.start_battle(character_id, "road_wolf", ENEMIES["road_wolf"]["hp"])
    battle_before = db.get_battle(character_id)
    callback = SimpleNamespace(
        data=f"battle:ability:{character_id}:bastion_wallbreak",
        from_user=SimpleNamespace(id=other_user_id),
        message=SimpleNamespace(edit_text=AsyncMock()),
        answer=AsyncMock(),
    )

    asyncio.run(battle_ability_callback(callback, db))

    assert db.get_battle(character_id) == battle_before
    callback.answer.assert_awaited_once_with(
        "No tienes un combate activo.", show_alert=True
    )



def test_talent_keyboard_exposes_both_independent_branches():
    combat = callback_data(talent_board_keyboard(123, [], "combat"))
    expedition = callback_data(talent_board_keyboard(123, [], "expedition"))

    assert "talent:board:123:c" in combat
    assert "talent:board:123:e" in combat
    assert "talent:board:123:c" in expedition
    assert "talent:board:123:e" in expedition


def test_talent_board_callback_opens_expedition_branch(monkeypatch):
    character = {"id": 123}
    db = SimpleNamespace(get_character=lambda character_id, user_id: character)
    callback = SimpleNamespace(
        data="talent:board:123:e",
        from_user=SimpleNamespace(id=456),
        message=object(),
        answer=AsyncMock(),
    )
    show_board = AsyncMock()
    monkeypatch.setattr(handlers, "_show_talent_board", show_board)

    asyncio.run(talent_board_callback(callback, db))

    show_board.assert_awaited_once_with(
        callback.message, db, 123, 456, branch_id="expedition", edit=True
    )


def test_talent_invest_callback_saves_expedition_branch(monkeypatch):
    character = {"id": 123}
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        invest_talent_point=lambda character_id, talent_id, branch_id: (
            character_id == 123 and talent_id == "bastion_exp_march_guard"
            and branch_id == "expedition"
        ),
    )
    callback = SimpleNamespace(
        data="talent:invest:123:e:bastion_exp_march_guard",
        from_user=SimpleNamespace(id=456),
        message=object(),
        answer=AsyncMock(),
    )
    show_board = AsyncMock()
    monkeypatch.setattr(handlers, "_show_talent_board", show_board)

    asyncio.run(talent_invest_callback(callback, db))

    callback.answer.assert_awaited_once_with("Punto de talento invertido.")
    show_board.assert_awaited_once_with(
        callback.message, db, 123, 456, branch_id="expedition", edit=True
    )



def test_character_screen_explains_the_current_level_cap():
    character = {
        "name": "CapHero", "faction_id": "pacto", "race_id": "auralis",
        "class_id": "bastion", "level": 40, "xp": 12500,
    }

    rendered = _character_text(character)

    assert "Límite actual alcanzado (40)" in rendered
    assert "12500 XP acumulada para futuras expansiones" in rendered


def test_character_screen_keeps_normal_experience_before_level_cap():
    character = {
        "name": "GrowingHero", "faction_id": "pacto", "race_id": "auralis",
        "class_id": "bastion", "level": 12, "xp": 340,
    }

    rendered = _character_text(character)

    assert "Nivel 12 · Experiencia 340" in rendered
    assert "Límite actual alcanzado" not in rendered



def test_character_screen_shows_current_health_and_regeneration_rate():
    character = {
        "name": "HealthHero",
        "faction_id": "pacto",
        "race_id": "auralis",
        "class_id": "bastion",
        "level": 1,
        "xp": 0,
        "gold": 25,
    }

    rendered = _character_text(character, {"hp": 55, "max_hp": 100})

    assert "❤️ Salud: <b>55/100</b>" in rendered
    assert "Regeneración: <b>+5 salud/minuto</b>" in rendered
    assert "fuera de combate" in rendered
    assert "Vuelve a abrir esta ficha" in rendered


def test_opening_character_sheet_applies_elapsed_health_regeneration(tmp_path):
    import time

    db = GameDatabase(tmp_path / "open-character-regeneration.sqlite3")
    db.initialize()
    telegram_id = 7630
    character_id = create_hero(db, telegram_id)
    with db.connection() as conn:
        conn.execute(
            """UPDATE character_stats
               SET hp=50,health_regen_at=?
               WHERE character_id=?""",
            (time.time() - 60, character_id),
        )

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"char:{character_id}",
        from_user=SimpleNamespace(id=telegram_id),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.open_character(callback, db))

    rendered = message.edit_text.await_args.args[0]
    assert "❤️ Salud: <b>55/100</b>" in rendered
    assert "Regeneración: <b>+5 salud/minuto</b>" in rendered
    callback.answer.assert_awaited_once()


def test_character_screen_displays_current_gold_balance():
    character = {
        "name": "GoldHero", "faction_id": "pacto", "race_id": "auralis",
        "class_id": "bastion", "level": 8, "xp": 90, "gold": 12345,
    }

    rendered = _character_text(character)

    assert "💰 Oro disponible: <b>12.345</b>" in rendered


def test_bank_keyboard_paginates_deposits_and_withdrawals():
    rows = [{"item_id": f"item_{index:02d}", "quantity": index + 1} for index in range(27)]

    first_deposit = callback_data(bank_keyboard(789, rows, page=0))
    second_deposit = callback_data(bank_keyboard(789, rows, page=1))
    third_deposit = callback_data(bank_keyboard(789, rows, page=2))
    second_withdraw = callback_data(bank_keyboard(789, rows, in_bank=True, page=1))

    assert "bank:deposit:789:0:item_00:1" in first_deposit
    assert "bank:deposit:789:0:item_11:12" in first_deposit
    assert "bank:deposit:789:0:item_12:13" not in first_deposit
    assert "bank:page:789:deposit:1" in first_deposit

    assert "bank:deposit:789:1:item_12:13" in second_deposit
    assert "bank:page:789:deposit:0" in second_deposit
    assert "bank:page:789:deposit:2" in second_deposit

    assert "bank:deposit:789:2:item_24:25" in third_deposit
    assert "bank:page:789:deposit:1" in third_deposit

    assert "bank:withdraw:789:1:item_12:13" in second_withdraw
    assert "bank:page:789:withdraw:0" in second_withdraw


def test_bank_page_callback_edits_existing_screen_for_requested_page():
    rows = [{"item_id": f"item_{index:02d}", "quantity": 1} for index in range(15)]
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: {"id": character_id},
        get_items=lambda character_id, location="inventory": rows,
    )
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data="bank:page:789:deposit:1",
        from_user=SimpleNamespace(id=456),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(bank_page_callback(callback, db))

    callback.answer.assert_awaited_once()
    message.edit_text.assert_awaited_once()
    rendered = message.edit_text.await_args.args[0]
    assert "Página 2/2" in rendered
    assert "item_12" in rendered and "item_14" in rendered
    assert "item_00" not in rendered



def test_bank_buttons_show_human_readable_item_names():
    markup = bank_keyboard(
        789, [{"item_id": "rusty_sword", "quantity": 2}]
    )
    button = markup.inline_keyboard[0][0]

    assert "Espada de guardia gastada" in button.text
    assert button.callback_data == "bank:deposit:789:0:rusty_sword:2"



def test_bank_deposit_withdraw_callbacks_move_items_and_edit_the_same_screen(tmp_path):
    db = GameDatabase(tmp_path / "bank-callbacks.sqlite3")
    db.initialize()
    telegram_id = 778
    character_id = create_hero(db, telegram_id)
    assert db.add_item(character_id, "aster_blade", 2)

    message = SimpleNamespace(edit_text=AsyncMock())
    deposit = SimpleNamespace(
        data=f"bank:deposit:{character_id}:0:aster_blade:2",
        from_user=SimpleNamespace(id=telegram_id),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.bank_deposit(deposit, db))

    deposit.answer.assert_awaited_once_with("Guardado en el banco.")
    assert db.get_items(character_id, "bank_storage") == [
        {"item_id": "aster_blade", "quantity": 2}
    ]
    assert not any(
        row["item_id"] == "aster_blade" for row in db.get_items(character_id)
    )
    message.edit_text.assert_awaited_once()
    assert "Filo de Aster" in message.edit_text.await_args.args[0]

    withdraw = SimpleNamespace(
        data=f"bank:withdraw:{character_id}:0:aster_blade:2",
        from_user=SimpleNamespace(id=telegram_id),
        message=message,
        answer=AsyncMock(),
    )
    asyncio.run(handlers.bank_withdraw(withdraw, db))

    withdraw.answer.assert_awaited_once_with("Retirado a la mochila.")
    assert {"item_id": "aster_blade", "quantity": 2} in db.get_items(character_id)
    assert db.get_items(character_id, "bank_storage") == []
    assert message.edit_text.await_count == 2

    # Un botón antiguo repetido ya no puede transferir los mismos objetos otra vez.
    stale = SimpleNamespace(
        data=f"bank:withdraw:{character_id}:0:aster_blade:2",
        from_user=SimpleNamespace(id=telegram_id),
        message=message,
        answer=AsyncMock(),
    )
    asyncio.run(handlers.bank_withdraw(stale, db))

    stale.answer.assert_awaited_once_with(
        "Ya no tienes esa cantidad en el banco.", show_alert=True
    )
    assert {"item_id": "aster_blade", "quantity": 2} in db.get_items(character_id)
    assert db.get_items(character_id, "bank_storage") == []


def test_quest_board_keyboard_paginates_long_journal_without_losing_actions():
    from keyboards import quest_board_keyboard

    actions = [(f"Misión {index}", f"quest:accept:123:quest_{index}") for index in range(8)]
    first = callback_data(quest_board_keyboard(123, actions, page=0, page_count=6))
    last = callback_data(quest_board_keyboard(123, actions, page=5, page_count=6))

    assert "quest:accept:123:quest_0" in first
    assert "quest:accept:123:quest_7" in first
    assert "quest:board:123:1" in first
    assert "quest:board:123:4" in last
    assert "quest:board:123:5" in last
    assert "quest:board:123:6" not in last
    assert "char:123" in last


def test_quest_board_callback_accepts_old_and_new_pagination_format(monkeypatch):
    character = {"id": 123, "name": "Test", "level": 1}
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character if character_id == 123 else None,
        get_quest=lambda character_id, quest_id: None,
    )
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data="quest:board:123:1",
        from_user=SimpleNamespace(id=456),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.quest_board(callback, db))

    callback.answer.assert_awaited_once()
    message.edit_text.assert_awaited_once()
    rendered = message.edit_text.await_args.args[0]
    assert "Página 2/" in rendered

def test_malformed_inventory_and_equipment_callbacks_return_alerts_instead_of_crashing():
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: {"id": character_id},
        unequip_item=lambda character_id, slot: False,
    )
    cases = [
        (handlers.item_bag_callback, "item:bag:not-a-number", "Personaje inválido."),
        (handlers.equipment_callback, "item:equipment:not-a-number", "Personaje inválido."),
        (handlers.item_unequip_callback, "item:unequip:not-a-number:weapon", "Personaje inválido."),
        (handlers.item_unequip_callback, "item:unequip:123:not-a-slot", "Espacio de equipo inválido."),
    ]

    for handler, data, expected_message in cases:
        callback = SimpleNamespace(
            data=data,
            from_user=SimpleNamespace(id=456),
            message=None,
            answer=AsyncMock(),
        )

        asyncio.run(handler(callback, db))

        callback.answer.assert_awaited_once_with(expected_message, show_alert=True)

def test_inventory_callbacks_cannot_equip_or_unequip_another_users_character(tmp_path):
    db = GameDatabase(tmp_path / "inventory-owner.sqlite3")
    db.initialize()
    owner_id, other_user_id = 1201, 1202
    character_id = create_hero(db, owner_id)

    assert db.add_item(character_id, "rusty_sword")
    assert db.equip_item(character_id, "rusty_sword", "weapon", 1)
    equipment_before = db.get_equipment(character_id)
    inventory_before = db.get_items(character_id)

    message = SimpleNamespace(edit_text=AsyncMock())
    equip_callback = SimpleNamespace(
        data=f"item:equip:{character_id}:0:rusty_sword",
        from_user=SimpleNamespace(id=other_user_id),
        message=message,
        answer=AsyncMock(),
    )
    unequip_callback = SimpleNamespace(
        data=f"item:unequip:{character_id}:weapon",
        from_user=SimpleNamespace(id=other_user_id),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.item_equip_callback(equip_callback, db))
    asyncio.run(handlers.item_unequip_callback(unequip_callback, db))

    assert db.get_equipment(character_id) == equipment_before
    assert db.get_items(character_id) == inventory_before
    equip_callback.answer.assert_awaited_once_with(
        "Objeto o personaje inválido.", show_alert=True
    )
    unequip_callback.answer.assert_awaited_once_with(
        "Personaje ajeno.", show_alert=True
    )
    message.edit_text.assert_not_awaited()


def test_exploration_screen_explains_periodic_health_regeneration(tmp_path):
    import time

    db = GameDatabase(tmp_path / "exploration-regeneration.sqlite3")
    db.initialize()
    telegram_id = 7631
    character_id = create_hero(db, telegram_id)
    with db.connection() as conn:
        conn.execute(
            """UPDATE character_stats
               SET hp=50,health_regen_at=?
               WHERE character_id=?""",
            (time.time() - 60, character_id),
        )

    message = SimpleNamespace(edit_text=AsyncMock(), answer=AsyncMock())
    asyncio.run(
        handlers._show_fight_menu(
            message, db, character_id, telegram_id, edit=True
        )
    )

    rendered = message.edit_text.await_args.args[0]
    assert "Tu salud: <b>55/100</b>" in rendered
    assert "+5 salud" in rendered
    assert "minuto completo fuera de combate" in rendered
    assert "tiempo desconectado también cuenta" in rendered
    assert "Vuelve a abrir Explorar" in rendered


def test_fight_start_rejects_previous_region_boss_from_stale_keyboard():
    character = {"id": 123, "level": 21}
    start_battle = lambda *args: pytest.fail("A stale previous-region boss must not start")
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_quest=lambda character_id, quest_id: None,
        get_daily_quest=lambda character_id, day_key: None,
        start_battle=start_battle,
    )
    callback = SimpleNamespace(
        data="fight:start:123:cuenca_chronicler",
        from_user=SimpleNamespace(id=456),
        message=None,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.fight_start_callback(callback, db))

    callback.answer.assert_awaited_once_with(
        "Ese enemigo no pertenece a tu región o rango actual y no tienes un objetivo activo que lo requiera.",
        show_alert=True,
    )


def test_fight_start_allows_finishing_an_active_hunt_after_leveling_past_enemy_range():
    character = {"id": 123, "level": 16}
    start_calls = []
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_quest=lambda character_id, quest_id: (
            {"status": "active", "progress": 0}
            if quest_id == "rift_leapers_15" else None
        ),
        get_daily_quest=lambda character_id, day_key: None,
        start_battle=lambda *args: (start_calls.append(args) or True),
    )
    callback = SimpleNamespace(
        data="fight:start:123:rift_leaper",
        from_user=SimpleNamespace(id=456),
        message=None,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.fight_start_callback(callback, db))

    assert len(start_calls) == 1
    callback.answer.assert_awaited_once_with("¡El encuentro ha comenzado!")


def test_fight_start_allows_finishing_an_active_daily_contract_after_leveling_up():
    character = {"id": 123, "level": 5}
    start_calls = []
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_quest=lambda character_id, quest_id: None,
        get_daily_quest=lambda character_id, day_key: {
            "status": "active", "enemy_id": "road_wolf",
            "progress": 0, "target_count": 2,
        },
        start_battle=lambda *args: (start_calls.append(args) or True),
    )
    callback = SimpleNamespace(
        data="fight:start:123:road_wolf",
        from_user=SimpleNamespace(id=456),
        message=None,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.fight_start_callback(callback, db))

    assert len(start_calls) == 1
    callback.answer.assert_awaited_once_with("¡El encuentro ha comenzado!")

@pytest.mark.parametrize("command_handler", [handlers.start, handlers.characters_command])
def test_main_menu_commands_close_abandoned_character_creation(command_handler):
    cancelled = []
    saved_refs = []
    user_updates = []
    sent = SimpleNamespace(chat=SimpleNamespace(id=456), message_id=654)
    db = SimpleNamespace(
        upsert_user=lambda *args: user_updates.append(args),
        cancel_session=lambda user_id: cancelled.append(user_id),
        list_characters=lambda user_id: [],
        get_session=lambda user_id: None,
        set_session_menu_message=lambda *args: saved_refs.append(args),
    )
    user = SimpleNamespace(id=456, username="tester", first_name="Tester")
    message = SimpleNamespace(
        from_user=user,
        chat=SimpleNamespace(id=456),
        bot=SimpleNamespace(edit_message_text=AsyncMock()),
        answer=AsyncMock(return_value=sent),
    )

    asyncio.run(command_handler(message, db))

    assert cancelled == [456]
    assert user_updates == [(456, "tester", "Tester")]
    message.answer.assert_awaited_once()
    assert saved_refs == [(456, 456, 654)]


def test_character_name_is_ignored_outside_the_chat_with_the_creation_menu():
    db = SimpleNamespace(
        get_session=lambda user_id: {
            "step": "name",
            "menu_chat_id": -100123,
            "faction_id": "pacto",
            "race_id": "auralis",
            "class_id": "bastion",
        },
        create_character_from_session=lambda *args: pytest.fail(
            "A name from another chat must not consume the creation session"
        ),
    )
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=456),
        chat=SimpleNamespace(id=-100999),
        text="Nombre no solicitado",
        delete=AsyncMock(),
    )

    asyncio.run(handlers.receive_character_name(message, db))

    message.delete.assert_not_awaited()

def test_active_battle_with_removed_enemy_shows_safe_recovery_instead_of_new_fights():
    character = {"id": 321, "name": "OldHero", "level": 12}
    battle = {
        "character_id": 321, "enemy_id": "enemy_removed_in_update",
        "status": "active", "player_hp": 64, "enemy_hp": 28, "round": 3,
    }
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_battle=lambda character_id: battle,
    )
    message = SimpleNamespace(edit_text=AsyncMock(), answer=AsyncMock())

    asyncio.run(
        handlers._show_fight_menu(message, db, 321, 456, edit=True)
    )

    message.edit_text.assert_awaited_once()
    rendered = message.edit_text.await_args.args[0]
    markup = message.edit_text.await_args.kwargs["reply_markup"]
    actions = callback_data(markup)
    assert "Encuentro antiguo no disponible" in rendered
    assert "salud restante" in rendered
    assert "battle:flee:321" in actions
    assert "char:321" in actions
    assert not any(action.startswith("fight:start:") for action in actions)


def test_flee_button_can_close_a_saved_battle_with_removed_enemy():
    battle = {"status": "active", "round": 3}
    flee_calls = []
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: {"id": character_id},
        get_battle=lambda character_id: battle,
        flee_battle=lambda character_id, round_number: (
            flee_calls.append((character_id, round_number)) or True
        ),
    )
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data="battle:flee:321",
        from_user=SimpleNamespace(id=456),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.battle_flee_callback(callback, db))

    assert flee_calls == [(321, 3)]
    callback.answer.assert_awaited_once_with("Has escapado.")
    message.edit_text.assert_awaited_once()

def test_stale_battle_attack_button_opens_recovery_screen_when_enemy_was_removed():
    character = {"id": 654, "level": 12}
    battle = {
        "character_id": 654, "enemy_id": "enemy_removed_in_update",
        "status": "active", "player_hp": 61, "enemy_hp": 19, "round": 4,
    }
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_battle=lambda character_id: battle,
    )
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data="battle:attack:654",
        from_user=SimpleNamespace(id=456),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(
        handlers._handle_battle_action(callback, db, "attack", character_id=654)
    )

    callback.answer.assert_awaited_once_with(
        "El enemigo ya no está disponible. Cierra el encuentro antiguo para continuar.",
        show_alert=True,
    )
    message.edit_text.assert_awaited_once()
    rendered = message.edit_text.await_args.args[0]
    markup = message.edit_text.await_args.kwargs["reply_markup"]
    actions = callback_data(markup)
    assert "Encuentro antiguo no disponible" in rendered
    assert "battle:flee:654" in actions
    assert "char:654" in actions

def test_continue_intro_starts_a_clean_creation_session_and_binds_menu_reference():
    started = []
    menu_refs = []
    db = SimpleNamespace(
        begin_character_creation=lambda user_id: started.append(user_id),
        set_session_menu_message=lambda *args: menu_refs.append(args),
    )
    message = SimpleNamespace(
        edit_text=AsyncMock(), chat=SimpleNamespace(id=-100456), message_id=701,
    )
    callback = SimpleNamespace(
        from_user=SimpleNamespace(id=456),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.continue_intro(callback, db))

    assert started == [456]
    assert menu_refs == [(456, -100456, 701)]
    callback.answer.assert_awaited_once()
    message.edit_text.assert_awaited_once()
    actions = callback_data(message.edit_text.await_args.kwargs["reply_markup"])
    assert "faction:pacto" in actions
    assert "faction:legion" in actions


def test_new_character_starts_a_clean_creation_session_and_binds_menu_reference():
    started = []
    menu_refs = []
    db = SimpleNamespace(
        begin_character_creation=lambda user_id: started.append(user_id),
        set_session_menu_message=lambda *args: menu_refs.append(args),
    )
    message = SimpleNamespace(
        edit_text=AsyncMock(), chat=SimpleNamespace(id=-100457), message_id=702,
    )
    callback = SimpleNamespace(
        from_user=SimpleNamespace(id=457),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.new_character(callback, db))

    assert started == [457]
    assert menu_refs == [(457, -100457, 702)]
    callback.answer.assert_awaited_once()
    message.edit_text.assert_awaited_once()


def test_stale_faction_callback_cannot_reopen_a_cancelled_creation():
    db = SimpleNamespace(
        get_session=lambda user_id: None,
        set_session=lambda *args, **kwargs: pytest.fail(
            "A stale faction button must not create a new session"
        ),
    )
    callback = SimpleNamespace(
        data="faction:pacto",
        from_user=SimpleNamespace(id=458),
        message=SimpleNamespace(edit_text=AsyncMock()),
        answer=AsyncMock(),
    )

    asyncio.run(handlers.choose_faction(callback, db))

    callback.answer.assert_awaited_once_with(
        "Este menú de creación ya no está vigente. Comienza otra creación desde el menú de personajes.",
        show_alert=True,
    )
    callback.message.edit_text.assert_not_awaited()

@pytest.mark.parametrize(
    ("handler_name", "step", "callback_data_value", "selection"),
    [
        ("choose_faction", "faction", "faction:pacto", {}),
        ("choose_race", "race", "race:auralis", {"faction_id": "pacto"}),
        (
            "choose_class", "class", "class:bastion",
            {"faction_id": "pacto", "race_id": "auralis"},
        ),
    ],
)
def test_old_creation_message_cannot_change_a_new_session(
    handler_name, step, callback_data_value, selection
):
    session = {
        "step": step,
        "menu_chat_id": -100555,
        "menu_message_id": 100,
        "faction_id": None,
        "race_id": None,
        "class_id": None,
        **selection,
    }
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        set_session=lambda *args, **kwargs: pytest.fail(
            "A callback from an older creation message must not change the active session"
        ),
    )
    callback = SimpleNamespace(
        data=callback_data_value,
        from_user=SimpleNamespace(id=459),
        message=SimpleNamespace(
            chat=SimpleNamespace(id=-100555),
            message_id=101,  # Same chat, but a previous menu message.
            edit_text=AsyncMock(),
        ),
        answer=AsyncMock(),
    )

    asyncio.run(getattr(handlers, handler_name)(callback, db))

    callback.answer.assert_awaited_once()
    assert callback.answer.await_args.kwargs["show_alert"] is True
    callback.message.edit_text.assert_not_awaited()



def test_opening_existing_character_cancels_incomplete_creation_without_changing_character(tmp_path):
    db = GameDatabase(tmp_path / "open-existing-character.sqlite3")
    db.initialize()
    character_id = create_hero(db, 7701)
    db.begin_character_creation(7701)
    session_before = db.get_session(7701)
    assert session_before["step"] == "faction"

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"char:{character_id}",
        from_user=SimpleNamespace(id=7701),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.open_character(callback, db))

    assert db.get_session(7701)["step"] == "idle"
    assert db.get_character(character_id, 7701)["name"] == "HistoryHero7701"
    callback.answer.assert_awaited_once()
    message.edit_text.assert_awaited_once()
    assert "HistoryHero7701" in message.edit_text.await_args.args[0]


def test_opening_another_users_character_does_not_cancel_callers_creation(tmp_path):
    db = GameDatabase(tmp_path / "open-other-character.sqlite3")
    db.initialize()
    owned_character_id = create_hero(db, 7702)
    db.upsert_user(7703, "other", "Other")
    other_character_id = db.create_character(
        7703, "OtherHero", "pacto", "auralis", "bastion"
    )
    db.begin_character_creation(7702)

    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data=f"char:{other_character_id}",
        from_user=SimpleNamespace(id=7702),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.open_character(callback, db))

    assert db.get_session(7702)["step"] == "faction"
    assert db.get_character(owned_character_id, 7702)["name"] == "HistoryHero7702"
    callback.answer.assert_awaited_once_with("No encontré ese personaje.", show_alert=True)
    message.edit_text.assert_not_awaited()


def test_current_faction_menu_advances_to_race_and_keeps_same_message_reference():
    session = {
        "step": "faction", "faction_id": None, "race_id": None, "class_id": None,
        "menu_chat_id": -100700, "menu_message_id": 700,
    }
    updates = []
    menu_refs = []
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        advance_creation_session=lambda user_id, expected, next_step, **values: (
            session.update({
                "step": next_step,
                "menu_chat_id": values.get("chat_id"),
                "menu_message_id": values.get("message_id"),
                **{
                    key: value for key, value in values.items()
                    if key not in {"chat_id", "message_id"}
                },
            }),
            updates.append((next_step, {
                key: value for key, value in values.items()
                if key not in {"chat_id", "message_id"}
            })),
            True,
        )[-1],
        set_session_menu_message=lambda *args: menu_refs.append(args),
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100700), message_id=700, edit_text=AsyncMock()
    )
    callback = SimpleNamespace(
        data="faction:legion",
        from_user=SimpleNamespace(id=700),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.choose_faction(callback, db))

    assert session["step"] == "race"
    assert session["faction_id"] == "legion"
    assert updates == [("race", {"faction_id": "legion"})]
    assert menu_refs == []
    assert session["menu_chat_id"] == -100700
    assert session["menu_message_id"] == 700
    message.edit_text.assert_awaited_once()


def test_current_race_menu_advances_to_class_and_keeps_same_message_reference():
    session = {
        "step": "race", "faction_id": "pacto", "race_id": None, "class_id": None,
        "menu_chat_id": -100701, "menu_message_id": 701,
    }
    updates = []
    menu_refs = []
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        advance_creation_session=lambda user_id, expected, next_step, **values: (
            session.update({
                "step": next_step,
                "menu_chat_id": values.get("chat_id"),
                "menu_message_id": values.get("message_id"),
                **{
                    key: value for key, value in values.items()
                    if key not in {"chat_id", "message_id"}
                },
            }),
            updates.append((next_step, {
                key: value for key, value in values.items()
                if key not in {"chat_id", "message_id"}
            })),
            True,
        )[-1],
        set_session_menu_message=lambda *args: menu_refs.append(args),
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100701), message_id=701, edit_text=AsyncMock()
    )
    callback = SimpleNamespace(
        data="race:auralis",
        from_user=SimpleNamespace(id=701),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.choose_race(callback, db))

    assert session["step"] == "class"
    assert session["race_id"] == "auralis"
    assert updates == [("class", {"race_id": "auralis"})]
    assert menu_refs == []
    assert session["menu_chat_id"] == -100701
    assert session["menu_message_id"] == 701
    message.edit_text.assert_awaited_once()


def test_current_class_menu_advances_to_name_and_keeps_same_message_reference():
    session = {
        "step": "class", "faction_id": "pacto", "race_id": "auralis", "class_id": None,
        "menu_chat_id": -100702, "menu_message_id": 702,
    }
    updates = []
    menu_refs = []
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        advance_creation_session=lambda user_id, expected, next_step, **values: (
            session.update({
                "step": next_step,
                "menu_chat_id": values.get("chat_id"),
                "menu_message_id": values.get("message_id"),
                **{
                    key: value for key, value in values.items()
                    if key not in {"chat_id", "message_id"}
                },
            }),
            updates.append((next_step, {
                key: value for key, value in values.items()
                if key not in {"chat_id", "message_id"}
            })),
            True,
        )[-1],
        set_session_menu_message=lambda *args: menu_refs.append(args),
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100702), message_id=702, edit_text=AsyncMock()
    )
    callback = SimpleNamespace(
        data="class:bastion",
        from_user=SimpleNamespace(id=702),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.choose_class(callback, db))

    assert session["step"] == "name"
    assert session["class_id"] == "bastion"
    assert updates == [("name", {"class_id": "bastion"})]
    assert menu_refs == []
    assert session["menu_chat_id"] == -100702
    assert session["menu_message_id"] == 702
    message.edit_text.assert_awaited_once()

@pytest.mark.parametrize(
    ("command_handler", "user_id"),
    [(handlers.start, 8801), (handlers.characters_command, 8802)],
)
def test_start_and_personajes_edit_the_saved_menu_instead_of_sending_another_message(
    command_handler, user_id
):
    calls = []
    session = {
        "step": "idle",
        "menu_chat_id": -100880,
        "menu_message_id": 880,
    }
    bot = SimpleNamespace(edit_message_text=AsyncMock(return_value=True))
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=user_id, username="menu", first_name="Menu"),
        chat=SimpleNamespace(id=-100880),
        bot=bot,
        answer=AsyncMock(),
    )
    db = SimpleNamespace(
        upsert_user=lambda *args: None,
        cancel_session=lambda user: calls.append(("cancel", user)),
        get_session=lambda user: session,
        list_characters=lambda user: [],
        set_session_menu_message=lambda *args: pytest.fail(
            "Editing an existing menu must not create a new menu reference"
        ),
    )

    asyncio.run(command_handler(message, db))

    assert calls == [("cancel", user_id)]
    bot.edit_message_text.assert_awaited_once()
    kwargs = bot.edit_message_text.await_args.kwargs
    assert kwargs["chat_id"] == -100880
    assert kwargs["message_id"] == 880
    assert "PROLOGUE" not in kwargs["text"]
    message.answer.assert_not_awaited()


def test_start_sends_and_saves_a_menu_when_no_previous_menu_exists():
    saved_refs = []
    sent = SimpleNamespace(chat=SimpleNamespace(id=123), message_id=456)
    bot = SimpleNamespace(edit_message_text=AsyncMock())
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=8803, username="new", first_name="New"),
        chat=SimpleNamespace(id=123),
        bot=bot,
        answer=AsyncMock(return_value=sent),
    )
    db = SimpleNamespace(
        upsert_user=lambda *args: None,
        cancel_session=lambda user: None,
        get_session=lambda user: None,
        list_characters=lambda user: [],
        set_session_menu_message=lambda *args: saved_refs.append(args),
    )

    asyncio.run(handlers.start(message, db))

    message.answer.assert_awaited_once()
    bot.edit_message_text.assert_not_awaited()
    assert saved_refs == [(8803, 123, 456)]

def test_personajes_command_registers_first_time_user_before_saving_menu_state(tmp_path):
    db = GameDatabase(tmp_path / "first-personajes.sqlite3")
    db.initialize()
    sent = SimpleNamespace(chat=SimpleNamespace(id=1234), message_id=5678)
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=8804, username="first", first_name="First"),
        chat=SimpleNamespace(id=1234),
        bot=SimpleNamespace(edit_message_text=AsyncMock()),
        answer=AsyncMock(return_value=sent),
    )

    asyncio.run(handlers.characters_command(message, db))

    assert db.get_session(8804)["step"] == "idle"
    assert db.get_session(8804)["menu_chat_id"] == 1234
    assert db.get_session(8804)["menu_message_id"] == 5678
    assert db.get_character(1, 8804) is None
    message.answer.assert_awaited_once()

def test_saved_menu_from_another_chat_sends_new_screen_and_updates_reference():
    saved_refs = []
    session = {
        "step": "idle",
        "menu_chat_id": -100880,
        "menu_message_id": 71,
    }
    bot = SimpleNamespace(edit_message_text=AsyncMock())
    sent = SimpleNamespace(chat=SimpleNamespace(id=-100889), message_id=72)
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100889),
        bot=bot,
        answer=AsyncMock(return_value=sent),
    )
    db = SimpleNamespace(
        list_characters=lambda user_id: [],
        get_session=lambda user_id: session,
        set_session_menu_message=lambda *args: saved_refs.append(args),
    )

    asyncio.run(handlers._show_characters_from_command(message, db, 8805))

    bot.edit_message_text.assert_not_awaited()
    message.answer.assert_awaited_once()
    assert saved_refs == [(8805, -100889, 72)]


def test_deleted_saved_menu_sends_replacement_and_saves_new_reference(monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    session = {
        "step": "idle",
        "menu_chat_id": -100881,
        "menu_message_id": 881,
    }
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(
            side_effect=FakeTelegramBadRequest("Bad Request: message to edit not found")
        )
    )
    sent = SimpleNamespace(chat=SimpleNamespace(id=-100881), message_id=882)
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100881),
        bot=bot,
        answer=AsyncMock(return_value=sent),
    )
    saved_refs = []
    db = SimpleNamespace(
        list_characters=lambda user_id: [],
        get_session=lambda user_id: session,
        set_session_menu_message=lambda *args: saved_refs.append(args),
    )

    asyncio.run(handlers._show_characters_from_command(message, db, 8806))

    bot.edit_message_text.assert_awaited_once()
    message.answer.assert_awaited_once()
    assert saved_refs == [(8806, -100881, 882)]


def test_unchanged_saved_menu_does_not_send_duplicate_or_replace_reference(monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(
            side_effect=FakeTelegramBadRequest("Bad Request: message is not modified")
        )
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100882),
        bot=bot,
        answer=AsyncMock(),
    )
    db = SimpleNamespace(
        list_characters=lambda user_id: [],
        get_session=lambda user_id: {
            "step": "idle", "menu_chat_id": -100882, "menu_message_id": 883,
        },
        set_session_menu_message=lambda *args: pytest.fail(
            "An unchanged saved menu must not create a replacement"
        ),
    )

    asyncio.run(handlers._show_characters_from_command(message, db, 8807))

    bot.edit_message_text.assert_awaited_once()
    message.answer.assert_not_awaited()

def test_saved_menu_that_cannot_be_edited_is_replaced(monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(
            side_effect=FakeTelegramBadRequest("Bad Request: message can't be edited")
        )
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100890),
        bot=bot,
        answer=AsyncMock(
            return_value=SimpleNamespace(
                chat=SimpleNamespace(id=-100890), message_id=891
            )
        ),
    )
    replacements = []
    db = SimpleNamespace(
        list_characters=lambda user_id: [],
        get_session=lambda user_id: {
            "step": "idle", "menu_chat_id": -100890, "menu_message_id": 890,
        },
        set_session_menu_message=lambda *args: replacements.append(args),
    )

    asyncio.run(handlers._show_characters_from_command(message, db, 8808))

    bot.edit_message_text.assert_awaited_once()
    message.answer.assert_awaited_once()
    assert replacements == [(8808, -100890, 891)]

def test_healing_class_abilities_show_base_hp_restore_in_menu(monkeypatch):
    character = {"id": 42}
    profile = {
        "abilities": [{
            "id": "luminar_restoring_light",
            "name": "Luz restauradora",
            "description": "Una luz que hiere y sana.",
            "cooldown": 3,
            "heal": 18,
        }],
        "locked_abilities": [],
    }
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_battle=lambda character_id: {"status": "active"},
    )
    monkeypatch.setattr(handlers, "player_profile", lambda database, hero: profile)
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        data="battle:abilities:42",
        from_user=SimpleNamespace(id=700),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.battle_abilities_callback(callback, db))

    rendered = message.edit_text.await_args.args[0]
    assert "Luz restauradora" in rendered
    assert "Curación base: +18 de salud" in rendered
    assert "Recarga: cada 3 rondas" in rendered



def test_new_gear_reward_explains_stats_and_how_to_equip():
    item = handlers.get_item("wolf_pelt_boots")
    rendered = handlers._new_gear_reward_text(["wolf_pelt_boots"])

    assert item is not None
    assert "Equipo nuevo:" in rendered
    assert item["name"] in rendered
    assert handlers.SLOTS[item["slot"]] in rendered
    assert f"⚔️ +{item['attack']}" in rendered
    assert f"🛡️ +{item['defense']}" in rendered
    assert f"Nv. {item['level']}" in rendered
    assert "Abre <b>Mochila</b>" in rendered
    assert "pulsa «Equipar»" in rendered


def test_new_character_sheet_explains_that_starter_gear_must_be_equipped(tmp_path):
    from combat_engine import player_profile

    db = GameDatabase(tmp_path / "starter-equipment-guidance.sqlite3")
    db.initialize()
    character_id = create_hero(db, 7890)
    character = db.get_character(character_id, 7890)
    stats = db.get_character_stats(character_id)
    profile = player_profile(db, character, stats=stats)

    assert profile["equipment_piece_count"] == 0
    assert len(db.get_items(character_id)) > 0
    rendered = _character_text(character, stats, profile)
    assert "Tu kit inicial está en la mochila, todavía no equipado." in rendered
    assert "pulsa «Equipar» antes de combatir" in rendered


def test_character_sheet_displays_base_and_equipment_combat_stats(tmp_path):
    from combat_engine import player_profile

    db = GameDatabase(tmp_path / "character-combat-stats.sqlite3")
    db.initialize()
    character_id = create_hero(db, 7891)
    character = db.get_character(character_id, 7891)
    stats = db.get_character_stats(character_id)

    base_profile = player_profile(db, character, stats=stats)
    base_text = _character_text(character, stats, base_profile)
    assert "Ataque: <b>10</b> (base 10 + equipo 0)" in base_text
    assert "Defensa: <b>3</b> (base 3 + equipo 0" in base_text

    assert db.equip_item(character_id, "rusty_sword", "weapon", 1)
    equipped_stats = db.get_character_stats(character_id)
    equipped_profile = player_profile(db, character, stats=equipped_stats)
    equipped_text = _character_text(character, equipped_stats, equipped_profile)
    assert "Ataque: <b>12</b> (base 10 + equipo 2)" in equipped_text
    assert "Defensa: <b>3</b> (base 3 + equipo 0" in equipped_text


def test_character_name_handler_does_not_match_slash_commands():
    handler = next(
        item for item in handlers.router.message.handlers
        if item.callback is handlers.receive_character_name
    )
    message_filter = handler.filters[0].callback

    assert not message_filter(SimpleNamespace(text="/mochila"))
    assert not message_filter(SimpleNamespace(text="/inventario"))
    assert not message_filter(SimpleNamespace(text="/combatir"))
    assert not message_filter(SimpleNamespace(text="/explorar"))
    assert message_filter(SimpleNamespace(text="Kiriatos"))

def test_start_replaces_saved_menu_on_unrecognized_telegram_bad_request(monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(
            side_effect=FakeTelegramBadRequest("Bad Request: message reference is stale")
        )
    )
    sent = SimpleNamespace(chat=SimpleNamespace(id=8809), message_id=892)
    message = SimpleNamespace(
        chat=SimpleNamespace(id=8809),
        bot=bot,
        answer=AsyncMock(return_value=sent),
    )
    saved = []
    db = SimpleNamespace(
        list_characters=lambda user_id: [],
        get_session=lambda user_id: {
            "step": "idle", "menu_chat_id": 8809, "menu_message_id": 890,
        },
        set_session_menu_message=lambda *args: saved.append(args),
    )

    asyncio.run(handlers._show_characters_from_command(message, db, 8809))

    bot.edit_message_text.assert_awaited_once()
    message.answer.assert_awaited_once()
    assert saved == [(8809, 8809, 892)]

def test_character_creation_saves_replacement_menu_reference(monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    monkeypatch.setattr(handlers, "player_profile", lambda *args, **kwargs: {})
    monkeypatch.setattr(handlers, "_character_text", lambda *args, **kwargs: "Ficha del héroe")
    session = {
        "step": "name", "faction_id": "pacto", "race_id": "auralis",
        "class_id": "bastion", "menu_chat_id": 8810, "menu_message_id": 890,
    }
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(
            side_effect=FakeTelegramBadRequest("Bad Request: message is not editable")
        )
    )
    replacement = SimpleNamespace(chat=SimpleNamespace(id=8810), message_id=891)
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=8810),
        chat=SimpleNamespace(id=8810),
        text="Kiriatos",
        bot=bot,
        delete=AsyncMock(),
        answer=AsyncMock(return_value=replacement),
    )
    saved = []
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        create_character_from_session=lambda *args: 99,
        get_character=lambda character_id, user_id: {"id": character_id},
        get_character_stats=lambda character_id: {"hp": 100, "max_hp": 100},
        set_session_menu_message=lambda *args: saved.append(args),
    )

    asyncio.run(handlers.receive_character_name(message, db))

    bot.edit_message_text.assert_awaited_once()
    message.answer.assert_awaited_once()
    assert saved == [(8810, 8810, 891)]

def test_old_creation_cancel_button_cannot_cancel_the_current_session():
    session = {
        "step": "class", "menu_chat_id": 9900, "menu_message_id": 200,
    }
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        cancel_session=lambda user_id: pytest.fail("A stale cancel button must not cancel the new session"),
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=9900), message_id=199, edit_text=AsyncMock()
    )
    callback = SimpleNamespace(
        data="creation:cancel",
        from_user=SimpleNamespace(id=9900),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.cancel_creation(callback, db))

    callback.answer.assert_awaited_once()
    assert callback.answer.await_args.kwargs["show_alert"] is True
    message.edit_text.assert_not_awaited()


def test_old_intro_back_button_cannot_cancel_the_current_creation():
    session = {
        "step": "race", "menu_chat_id": 9901, "menu_message_id": 300,
    }
    db = SimpleNamespace(
        get_session=lambda user_id: session,
        cancel_session=lambda user_id: pytest.fail("An old intro button must not cancel the new session"),
        list_characters=lambda user_id: [],
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=9901), message_id=299, edit_text=AsyncMock()
    )
    callback = SimpleNamespace(
        data="intro:back",
        from_user=SimpleNamespace(id=9901),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.intro_back(callback, db))

    callback.answer.assert_awaited_once()
    assert callback.answer.await_args.kwargs["show_alert"] is True
    message.edit_text.assert_not_awaited()

def test_creation_transition_sends_and_saves_replacement_when_menu_cannot_be_edited(monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    replacement = SimpleNamespace(chat=SimpleNamespace(id=-100991), message_id=992)
    message = SimpleNamespace(
        edit_text=AsyncMock(
            side_effect=FakeTelegramBadRequest("Bad Request: message to edit not found")
        ),
        answer=AsyncMock(return_value=replacement),
    )
    saved = []
    db = SimpleNamespace(
        set_session_menu_message=lambda *args: saved.append(args)
    )

    asyncio.run(
        handlers._edit_creation_screen(
            message, db, 991, "Elige una raza", reply_markup=None
        )
    )

    message.edit_text.assert_awaited_once()
    message.answer.assert_awaited_once()
    assert saved == [(991, -100991, 992)]

def test_defeat_message_explains_zero_health_and_periodic_regeneration(monkeypatch):
    monkeypatch.setattr(
        handlers, "resolve_turn",
        lambda *args, **kwargs: {
            "outcome": "defeated", "player_hp": 0, "enemy_hp": 50,
            "log": "El enemigo te ha derrotado.",
        },
    )
    monkeypatch.setattr(
        handlers, "player_profile",
        lambda *args, **kwargs: {"max_hp": 100},
    )
    character = {"id": 992, "level": 1}
    battle = {
        "status": "active", "enemy_id": "road_wolf", "round": 1,
        "player_hp": 1, "enemy_hp": 50,
    }
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: character,
        get_battle=lambda character_id: battle,
        resolve_battle_round=lambda *args, **kwargs: True,
    )
    message = SimpleNamespace(edit_text=AsyncMock())
    callback = SimpleNamespace(
        from_user=SimpleNamespace(id=992),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(
        handlers._handle_battle_action(callback, db, "attack", character_id=992)
    )

    rendered = message.edit_text.await_args.args[0]
    assert "Tu salud quedó en 0" in rendered
    assert "Recuperas +5 de salud por cada minuto completo" in rendered
    assert "Has recuperado toda tu salud" not in rendered

def test_daily_contract_with_retired_enemy_shows_recovery_instead_of_crashing():
    db = SimpleNamespace(
        get_character=lambda character_id, user_id: {"id": character_id, "level": 10},
        get_daily_quest=lambda character_id, day_key: {
            "enemy_id": "retired_enemy_legacy",
            "status": "active",
            "progress": 0,
            "target_count": 2,
            "xp_reward": 10,
            "gold_reward": 5,
            "item_reward": None,
        },
    )
    callback = SimpleNamespace(
        data="daily:board:993",
        from_user=SimpleNamespace(id=993),
        message=None,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.daily_quest_board(callback, db))

    callback.answer.assert_awaited_once()
    assert callback.answer.await_args.kwargs["show_alert"] is True
    assert "retirado del catálogo" in callback.answer.await_args.args[0]

def test_character_list_keyboard_paginates_large_accounts():
    characters = [
        {"id": index, "name": f"Hero{index}", "level": index}
        for index in range(1, 26)
    ]

    first = character_list_keyboard(characters, page=0)
    last = character_list_keyboard(characters, page=2)

    first_actions = callback_data(first)
    last_actions = callback_data(last)
    first_character_ids = [
        value for value in first_actions if value.startswith("char:")
    ]
    last_character_ids = [
        value for value in last_actions if value.startswith("char:")
    ]

    assert first_character_ids == [f"char:{index}" for index in range(1, 11)]
    assert "characters:page:1" in first_actions
    assert "characters:page:2" not in first_actions
    assert last_character_ids == [f"char:{index}" for index in range(21, 26)]
    assert "characters:page:1" in last_actions
    assert "characters:page:3" not in last_actions
    assert len(first.inline_keyboard) <= 12


def test_character_page_callback_edits_existing_list_message():
    characters = [
        {"id": index, "name": f"Hero{index}", "level": index}
        for index in range(1, 26)
    ]
    saved = []
    canceled = []
    db = SimpleNamespace(
        list_characters=lambda user_id: characters,
        cancel_session=lambda user_id: canceled.append(user_id),
        set_session_menu_message=lambda *args: saved.append(args),
    )
    message = SimpleNamespace(
        chat=SimpleNamespace(id=-100994), message_id=994,
        edit_text=AsyncMock(),
    )
    callback = SimpleNamespace(
        data="characters:page:1",
        from_user=SimpleNamespace(id=994),
        message=message,
        answer=AsyncMock(),
    )

    asyncio.run(handlers.character_page_callback(callback, db))

    callback.answer.assert_awaited_once()
    rendered_text = message.edit_text.await_args.args[0]
    rendered_markup = message.edit_text.await_args.kwargs["reply_markup"]
    assert "Página 2/3" in rendered_text
    assert "char:11" in callback_data(rendered_markup)
    assert "char:20" in callback_data(rendered_markup)
    assert canceled == [994]
    assert saved == [(994, -100994, 994)]
