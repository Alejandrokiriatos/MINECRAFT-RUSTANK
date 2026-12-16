import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import handlers
from community_systems import get_community_text_input, set_community_text_input
from database import GameDatabase

CHAT_ID = 555001
OLD_MENU_ID = 1000
NEW_MENU_ID = 2000


def make_db(tmp_path, telegram_id=880, with_character=True):
    db = GameDatabase(tmp_path / "menu-refresh.sqlite3")
    db.initialize()
    db.upsert_user(telegram_id, "menu_test", "Menu Test")
    character_id = None
    if with_character:
        character_id = db.create_character(
            telegram_id, f"MenuHero{telegram_id}", "pacto", "auralis", "bastion"
        )
        db.set_session_menu_message(telegram_id, CHAT_ID, OLD_MENU_ID)
    return db, character_id


def make_message(telegram_id=880, text="hola", chat_type="private", bot=None):
    return SimpleNamespace(
        text=text,
        message_id=1500,
        chat=SimpleNamespace(id=CHAT_ID, type=chat_type),
        from_user=SimpleNamespace(
            id=telegram_id, is_bot=False, username="menu_test", first_name="Menu"
        ),
        reply_to_message=None,
        bot=bot,
        answer=AsyncMock(
            return_value=SimpleNamespace(
                chat=SimpleNamespace(id=CHAT_ID), message_id=NEW_MENU_ID
            )
        ),
        delete=AsyncMock(),
    )


def make_bot(order=None):
    def record(name, result=None):
        if order is not None:
            order.append(name)
        return result

    bot = SimpleNamespace()
    bot.copy_message = AsyncMock(
        side_effect=lambda **kw: record(
            "copy", SimpleNamespace(message_id=NEW_MENU_ID)
        )
    )
    bot.delete_message = AsyncMock(side_effect=lambda **kw: record("delete_old"))
    bot.edit_message_text = AsyncMock(side_effect=lambda **kw: record("edit"))
    return bot


def run_middleware(message, db, handler=None):
    if handler is None:
        async def handler(event, data):
            return "handled"
    middleware = handlers.MenuRefreshMiddleware()
    return asyncio.run(middleware(handler, message, {"db": db}))


def test_plain_text_reposts_menu_below_and_deletes_the_old_one(tmp_path):
    db, _ = make_db(tmp_path)
    bot = make_bot()
    message = make_message(bot=bot)

    assert run_middleware(message, db) == "handled"

    bot.copy_message.assert_awaited_once_with(
        chat_id=CHAT_ID, from_chat_id=CHAT_ID, message_id=OLD_MENU_ID
    )
    bot.delete_message.assert_awaited_once_with(
        chat_id=CHAT_ID, message_id=OLD_MENU_ID
    )
    message.answer.assert_not_awaited()
    session = db.get_session(880)
    assert session["menu_chat_id"] == CHAT_ID
    assert session["menu_message_id"] == NEW_MENU_ID


def test_pending_input_answer_is_processed_first_then_menu_reposted(tmp_path):
    db, character_id = make_db(tmp_path)
    db.upsert_user(881, "otro_jugador", "Otro")
    set_community_text_input(db, 880, "friend_add", character_id, OLD_MENU_ID, 999)
    order = []
    bot = make_bot(order)
    message = make_message(text="@otro_jugador", bot=bot)

    async def handler(event, data):
        order.append("handler")
        await handlers.receive_character_name(event, data["db"])

    run_middleware(message, db, handler)

    # La entrada se procesó (editó la pantalla padre) antes de reponer el menú.
    assert order.index("edit") < order.index("copy")
    assert get_community_text_input(db, 880) is None
    assert db.get_session(880)["menu_message_id"] == NEW_MENU_ID


def test_pending_input_left_waiting_is_not_cancelled_and_follows_the_menu(tmp_path):
    db, character_id = make_db(tmp_path)
    set_community_text_input(db, 880, "friend_add", character_id, OLD_MENU_ID, 999)
    bot = make_bot()
    message = make_message(text="/ayuda", bot=bot)

    run_middleware(message, db)

    pending = get_community_text_input(db, 880)
    assert pending is not None
    assert pending["parent_message_id"] == NEW_MENU_ID
    assert pending["prompt_message_id"] == 999


def test_deleted_old_menu_falls_back_to_character_list(tmp_path, monkeypatch):
    class FakeTelegramBadRequest(Exception):
        pass

    monkeypatch.setattr(handlers, "TelegramBadRequest", FakeTelegramBadRequest)
    db, _ = make_db(tmp_path)
    bot = make_bot()
    bot.copy_message = AsyncMock(
        side_effect=FakeTelegramBadRequest("Bad Request: message to copy not found")
    )
    bot.delete_message = AsyncMock(
        side_effect=FakeTelegramBadRequest("Bad Request: message to delete not found")
    )
    message = make_message(bot=bot)

    run_middleware(message, db)

    message.answer.assert_awaited_once()
    assert "Tus personajes" in message.answer.await_args.args[0]
    assert db.get_session(880)["menu_message_id"] == NEW_MENU_ID


def test_missing_menu_reference_sends_character_list(tmp_path):
    db, _ = make_db(tmp_path)
    with db.connection() as conn:
        conn.execute(
            "UPDATE creation_sessions SET menu_chat_id=NULL, menu_message_id=NULL "
            "WHERE telegram_id=880"
        )
    bot = make_bot()
    message = make_message(bot=bot)

    run_middleware(message, db)

    bot.copy_message.assert_not_awaited()
    message.answer.assert_awaited_once()
    assert db.get_session(880)["menu_message_id"] == NEW_MENU_ID


def test_group_chat_never_reposts_menu(tmp_path):
    db, _ = make_db(tmp_path)
    bot = make_bot()
    message = make_message(chat_type="supergroup", bot=bot)

    run_middleware(message, db)

    bot.copy_message.assert_not_awaited()
    message.answer.assert_not_awaited()
    assert db.get_session(880)["menu_message_id"] == OLD_MENU_ID


def test_player_without_character_gets_no_menu(tmp_path):
    db, _ = make_db(tmp_path, with_character=False)
    bot = make_bot()
    message = make_message(bot=bot)

    run_middleware(message, db)

    bot.copy_message.assert_not_awaited()
    message.answer.assert_not_awaited()


def test_character_creation_in_progress_is_not_interfered(tmp_path):
    db, _ = make_db(tmp_path)
    db.set_session(
        880, "name", faction_id="pacto", race_id="auralis", class_id="bastion"
    )
    db.set_session_menu_message(880, CHAT_ID, OLD_MENU_ID)
    bot = make_bot()
    message = make_message(text="NombreNuevo", bot=bot)

    run_middleware(message, db)

    bot.copy_message.assert_not_awaited()
    message.answer.assert_not_awaited()
    assert db.get_session(880)["menu_message_id"] == OLD_MENU_ID


def test_menu_command_does_not_duplicate_the_menu(tmp_path):
    db, _ = make_db(tmp_path)
    bot = make_bot()
    message = make_message(text="/menu", bot=bot)

    async def handler(event, data):
        await handlers.characters_command(event, data["db"])

    run_middleware(message, db, handler)

    # /menu editó la pantalla vigente y la reposición la bajó una sola vez:
    # ni un segundo menú enviado ni botones duplicados.
    bot.edit_message_text.assert_awaited_once()
    bot.copy_message.assert_awaited_once()
    bot.delete_message.assert_awaited_once_with(
        chat_id=CHAT_ID, message_id=OLD_MENU_ID
    )
    message.answer.assert_not_awaited()
    assert db.get_session(880)["menu_message_id"] == NEW_MENU_ID


def test_non_text_and_bot_messages_do_not_repost(tmp_path):
    db, _ = make_db(tmp_path)
    bot = make_bot()

    sticker = make_message(text=None, bot=bot)
    run_middleware(sticker, db)

    bot_message = make_message(bot=bot)
    bot_message.from_user = SimpleNamespace(id=999, is_bot=True)
    run_middleware(bot_message, db)

    bot.copy_message.assert_not_awaited()
    assert db.get_session(880)["menu_message_id"] == OLD_MENU_ID
