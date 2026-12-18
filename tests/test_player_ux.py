"""Mejoras visibles para el jugador: ayuda, mercado, grupo y mazmorra."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import handlers
from community_systems import (
    create_group, create_market_listing, get_group_for_character,
    invite_group_friend, accept_group_invite, request_friend, accept_friend,
    set_community_text_input, get_community_text_input,
)
from database import GameDatabase
from keyboards import character_actions_keyboard, community_keyboard


def make_hero(db, telegram_id, name, gold=0, level=1):
    db.upsert_user(telegram_id, f"user{telegram_id}", name)
    cid = db.create_character(telegram_id, name, "pacto", "auralis", "bastion")
    with db.connection() as conn:
        conn.execute(
            "UPDATE characters SET gold=?, level=? WHERE id=?", (gold, level, cid)
        )
    return cid


def fake_message(chat_type="private"):
    return SimpleNamespace(
        chat=SimpleNamespace(type=chat_type, id=1),
        message_id=10,
        edit_text=AsyncMock(),
        answer=AsyncMock(),
    )


def fake_callback(data, telegram_id, message=None):
    return SimpleNamespace(
        data=data,
        from_user=SimpleNamespace(id=telegram_id),
        message=message or fake_message(),
        answer=AsyncMock(),
    )


def callbacks_of(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row]


def test_character_and_community_menus_expose_all_systems():
    char_callbacks = callbacks_of(character_actions_keyboard(7))
    for expected in ("dungeon:list:7", "market:open:7", "group:open:7", "help:open:7"):
        assert expected in char_callbacks
    community_callbacks = callbacks_of(community_keyboard(7))
    for expected in ("group:open:7", "market:open:7", "dungeon:list:7", "help:open:7"):
        assert expected in community_callbacks


def test_help_and_unknown_command_answer_instead_of_silence():
    message = fake_message()
    asyncio.run(handlers.help_command(message))
    text = message.answer.await_args.args[0]
    assert "/mercado" in text and "/mazmorras" in text and "/grupo" in text

    message = fake_message()
    asyncio.run(handlers.unknown_command(message))
    assert "/ayuda" in message.answer.await_args.args[0]


def test_community_screen_has_no_literal_backslash_n(tmp_path):
    db = GameDatabase(tmp_path / "ux.sqlite3"); db.initialize()
    cid = make_hero(db, 101, "HeroeUx")
    message = fake_message()
    callback = fake_callback(f"community:open:{cid}", 101, message)
    asyncio.run(handlers.community_guild_menu_callback(callback, db))
    text = message.edit_text.await_args.args[0]
    assert "\\n" not in text
    assert "\n" in text


def test_market_requires_confirmation_and_own_listing_offers_withdraw(tmp_path):
    db = GameDatabase(tmp_path / "market-ux.sqlite3"); db.initialize()
    seller = make_hero(db, 201, "VendedorUx")
    buyer = make_hero(db, 202, "CompradorUx", gold=500)
    assert db.add_item(seller, "aster_blade", 1)
    listing_id = create_market_listing(db, seller, "aster_blade", 1, 120)
    assert listing_id

    # Pantalla del vendedor: retirar, no comprar lo suyo.
    message = fake_message()
    asyncio.run(handlers._show_market(
        message, db, db.get_character(seller, 201), edit=True))
    assert f"market:withdraw:{seller}:{listing_id}" in callbacks_of(
        message.edit_text.await_args.kwargs["reply_markup"])

    # Pulsar Comprar solo confirma: no descuenta oro.
    message = fake_message()
    callback = fake_callback(f"market:confirm:{buyer}:{listing_id}", 202, message)
    asyncio.run(handlers.market_callback(callback, db))
    assert db.get_character(buyer, 202)["gold"] == 500
    assert f"market:buy:{buyer}:{listing_id}" in callbacks_of(
        message.edit_text.await_args.kwargs["reply_markup"])

    # Confirmar compra una vez y deja navegación.
    message = fake_message()
    callback = fake_callback(f"market:buy:{buyer}:{listing_id}", 202, message)
    asyncio.run(handlers.market_callback(callback, db))
    assert db.get_character(buyer, 202)["gold"] == 380
    nav = callbacks_of(message.edit_text.await_args.kwargs["reply_markup"])
    assert f"market:open:{buyer}" in nav and f"char:{buyer}" in nav


def test_group_screen_does_not_autocreate_and_shows_real_leader(tmp_path):
    db = GameDatabase(tmp_path / "group-ux.sqlite3"); db.initialize()
    leader = make_hero(db, 301, "LiderUx")
    member = make_hero(db, 302, "MiembroUx")

    message = fake_message()
    asyncio.run(handlers._show_group(
        message, db, db.get_character(member, 302), 302, edit=True))
    assert get_group_for_character(db, member) is None
    assert f"group:create:{member}" in callbacks_of(
        message.edit_text.await_args.kwargs["reply_markup"])

    group_id = create_group(db, leader)
    request_friend(db, 301, "user302"); accept_friend(db, 302, 301)
    assert invite_group_friend(db, leader, 302) == "sent"
    assert accept_group_invite(db, 302, member, group_id)

    message = fake_message()
    asyncio.run(handlers._show_group(
        message, db, db.get_character(member, 302), 302, edit=True))
    text = message.edit_text.await_args.args[0]
    assert "Líder: LiderUx" in text
    assert "bastion" not in text  # clase legible, no id crudo


def test_dungeon_list_and_confirmation_do_not_start_run(tmp_path):
    db = GameDatabase(tmp_path / "dungeon-ux.sqlite3"); db.initialize()
    cid = make_hero(db, 401, "ExploradorUx", level=5)

    message = fake_message()
    asyncio.run(handlers._show_dungeons(
        message, db, db.get_character(cid, 401), edit=True))
    callbacks = callbacks_of(message.edit_text.await_args.kwargs["reply_markup"])
    confirm = [c for c in callbacks if c.startswith("dungeon:confirm:")]
    assert confirm and f"char:{cid}" in callbacks

    message = fake_message()
    callback = fake_callback(confirm[0], 401, message)
    asyncio.run(handlers.dungeon_confirm_callback(callback, db))
    callbacks = callbacks_of(message.edit_text.await_args.kwargs["reply_markup"])
    assert not any(c.startswith(f"dungeon:start:{cid}:") for c in callbacks)
    assert "Crea un grupo e invita a cuatro amigos." in message.edit_text.await_args.args[0]
    assert get_group_for_character(db, cid) is None  # nunca crea un grupo en solitario


def test_cancel_clears_social_text_input(tmp_path):
    db = GameDatabase(tmp_path / "cancel-ux.sqlite3"); db.initialize()
    cid = make_hero(db, 501, "CancelUx")
    set_community_text_input(db, 501, "friend_add", cid, 1, 2)
    assert get_community_text_input(db, 501)
    message = fake_message()
    message.from_user = SimpleNamespace(id=501)
    asyncio.run(handlers.cancel_command(message, db))
    assert get_community_text_input(db, 501) is None
    assert "Cancelado" in message.answer.await_args.args[0]


def test_edit_screen_sends_replacement_when_message_not_editable(monkeypatch):
    class FakeBadRequest(Exception):
        pass
    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeBadRequest)
    message = SimpleNamespace(
        edit_text=AsyncMock(side_effect=FakeBadRequest("message to edit not found")),
        answer=AsyncMock(return_value="replacement"),
    )
    result = asyncio.run(handlers._edit_screen(message, "Pantalla", reply_markup=None))
    assert result == "replacement"
    message.answer.assert_awaited_once()


def test_creation_name_is_not_stolen_by_pending_social_input(tmp_path):
    db = GameDatabase(tmp_path / "name-priority.sqlite3")
    db.initialize()
    hero = make_hero(db, 7001, "Primero")
    set_community_text_input(db, 7001, "friend_add", hero, 555, 556)
    db.set_session(7001, "name", "pacto", "auralis", "bastion")
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=7001, username="user7001", first_name="Uno"),
        chat=SimpleNamespace(id=7001, type="private"),
        reply_to_message=None,
        text="Segundo Heroe",
        bot=SimpleNamespace(
            edit_message_text=AsyncMock(return_value=True),
            delete_message=AsyncMock(return_value=True),
        ),
        delete=AsyncMock(return_value=True),
        answer=AsyncMock(return_value=SimpleNamespace(
            chat=SimpleNamespace(id=7001), message_id=999)),
    )
    asyncio.run(handlers.receive_character_name(message, db))
    names = [c["name"] for c in db.list_characters(7001)]
    assert "Segundo Heroe" in names
    assert get_community_text_input(db, 7001) is not None


def test_evento_without_arguments_shows_agenda_to_players(tmp_path):
    db = GameDatabase(tmp_path / "events-agenda.sqlite3")
    db.initialize()
    db.upsert_user(7002, "user7002", "Dos")
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=7002, username="user7002", first_name="Dos"),
        text="/evento",
        answer=AsyncMock(),
    )
    asyncio.run(handlers.community_event_admin_command(message, db))
    text = message.answer.await_args.args[0]
    assert "Eventos de la comunidad" in text
    assert "reservada" not in text


def test_help_and_character_menu_expose_professions():
    message = fake_message()
    asyncio.run(handlers.help_command(message))
    assert "/profesiones" in message.answer.await_args.args[0]
    assert "prof:open:7" in callbacks_of(character_actions_keyboard(7))


def test_professions_screen_opens_from_button_and_returns(tmp_path):
    from unittest.mock import AsyncMock
    import keyboards
    db = GameDatabase(tmp_path / "prof-ux.sqlite3"); db.initialize()
    cid = make_hero(db, 202, "ProfUx")
    message = fake_message()
    message.edit_text = AsyncMock()
    callback = fake_callback(f"prof:open:{cid}", 202, message)
    asyncio.run(handlers.professions_open(callback, db))
    text = message.edit_text.await_args.args[0]
    markup = message.edit_text.await_args.kwargs["reply_markup"]
    back = [b.callback_data for row in markup.inline_keyboard for b in row]
    assert "Profesiones" in text and "Cocina" in text
    assert f"char:{cid}" in back
    assert f"char:{cid}" in callbacks_of(keyboards.professions_keyboard(cid))

def test_telegram_quest_board_hides_future_levels_and_rejects_them(tmp_path):
    db = GameDatabase(tmp_path / "quest-cap-ux.sqlite3")
    db.initialize()
    cid = make_hero(db, 701, "QuestCapUx")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=40, xp=0 WHERE id=?", (cid,))

    message = fake_message()
    callback = fake_callback(f"quest:board:{cid}", 701, message)
    asyncio.run(handlers.quest_board(callback, db))
    board_text = message.edit_text.await_args.args[0]
    assert all(quest["level"] <= 40 for quest in handlers.QUESTS.values() if handlers._quest_is_current(quest))
    assert handlers.QUESTS["late_campaign_41"]["title"] not in board_text

    callback = fake_callback(f"quest:accept:{cid}:late_campaign_41", 701)
    asyncio.run(handlers.quest_accept(callback, db))
    assert callback.answer.await_args.kwargs.get("show_alert") is True
    assert "bloqueada" in callback.answer.await_args.args[0]


