import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from community_systems import get_guild_for_character
from database import GameDatabase
from handlers import receive_character_name, _guild_input_marker, _decode_guild_input_marker
from keyboards import (
    character_actions_keyboard,
    community_keyboard,
    community_friends_keyboard,
    community_referral_keyboard,
    community_events_keyboard,
    guild_friends_keyboard,
    guild_directory_keyboard,
    guild_member_actions_keyboard,
    guild_menu_keyboard,
)


def callback_values(markup):
    return [
        button.callback_data
        for row in markup.inline_keyboard
        for button in row
    ]


def test_character_menu_exposes_community_button():
    values = callback_values(character_actions_keyboard(41))
    assert "community:open:41" in values


def test_community_screen_opens_guilds_and_returns_to_character():
    values = callback_values(community_keyboard(42))
    assert "guild:open:42" in values
    assert "char:42" in values


def test_player_without_guild_sees_create_and_accept_invitation_buttons():
    values = callback_values(guild_menu_keyboard(
        43, None, [{"guild_id": 9, "guild_name": "Los Caminantes"}]
    ))
    assert "guild:create:43" in values
    assert "guild:directory:43:0" in values
    assert "guild:accept:43:9" in values
    assert all(not value.startswith("/") for value in values)


def test_guild_menu_exposes_social_actions_without_commands():
    guild = {
        "id": 5,
        "name": "Guardianes",
        "member_role": "leader",
        "members": [{"id": 101, "name": "Heroe", "role": "leader", "level": 3}],
    }
    values = callback_values(guild_menu_keyboard(44, guild))
    assert "guild:invite:list:44" in values
    assert "guild:members:44" in values
    assert "guild:chat:44" in values
    assert "guild:history:44" in values
    assert "guild:leave:confirm:44" in values


def test_friend_invite_buttons_use_friend_accounts():
    values = callback_values(guild_friends_keyboard(
        45, [{"telegram_id": 991, "username": "amigo", "first_name": "Amigo"}]
    ))
    assert "guild:invite:45:991" in values


def test_member_management_shows_only_actions_allowed_by_role():
    target = {"id": 102, "name": "Aliado", "role": "member"}
    leader_values = callback_values(guild_member_actions_keyboard(46, "leader", target))
    officer_values = callback_values(guild_member_actions_keyboard(46, "officer", target))
    assert "guild:role:46:102:officer" in leader_values
    assert "guild:kick:confirm:46:102" in leader_values
    assert "guild:role:46:102:officer" not in officer_values
    assert "guild:kick:confirm:46:102" in officer_values


def test_reply_to_guild_create_prompt_creates_guild_and_restores_menu(tmp_path):
    db = GameDatabase(tmp_path / "guild-ui.sqlite3")
    db.initialize()
    db.upsert_user(9901, "tester", "Tester")
    character_id = db.create_character(9901, "TesterHero", "pacto", "auralis", "bastion")
    marker = _guild_input_marker("create", character_id, 777)
    prompt = SimpleNamespace(
        from_user=SimpleNamespace(is_bot=True),
        text="Escribe el nombre del gremio.\n" + marker,
        message_id=778,
    )
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(return_value=True),
        delete_message=AsyncMock(return_value=True),
    )
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=9901, username="tester", first_name="Tester"),
        chat=SimpleNamespace(id=9901, type="private"),
        reply_to_message=prompt,
        text="Los Caminantes",
        bot=bot,
        delete=AsyncMock(return_value=True),
        answer=AsyncMock(),
    )

    asyncio.run(receive_character_name(message, db))

    guild = get_guild_for_character(db, character_id)
    assert guild is not None
    assert guild["name"] == "Los Caminantes"
    bot.edit_message_text.assert_awaited_once()
    bot.delete_message.assert_awaited_once()
    message.delete.assert_awaited_once()


def test_guild_input_marker_is_invisible_and_decodes_correctly():
    marker = _guild_input_marker("create", 1, 129)
    visible = marker.replace("\u2063", "").replace("\u200b", "").replace("\u200c", "")
    assert visible == ""
    assert "GAMEANK_GUILD_INPUT" not in marker
    assert _decode_guild_input_marker(marker) == ("create", 1, 129)


def test_public_guild_directory_has_join_search_and_page_buttons():
    guilds = [{"id": 9, "name": "Los Caminantes", "member_count": 7}]
    values = callback_values(
        guild_directory_keyboard(46, guilds, 2, has_next=True, has_previous=True)
    )
    assert "guild:join:46:9:2" in values
    assert "guild:directory:46:1" in values
    assert "guild:directory:46:3" in values
    assert "guild:search:46" in values
    assert "guild:open:46" in values


def test_reply_to_guild_search_prompt_shows_matching_guilds(tmp_path):
    from community_systems import create_guild

    db = GameDatabase(tmp_path / "guild-search-ui.sqlite3")
    db.initialize()
    db.upsert_user(9911, "guild_search_leader", "GuildSearchLeader")
    leader = db.create_character(
        9911, "SearchLeader", "pacto", "auralis", "bastion"
    )
    db.upsert_user(9912, "guild_search_guest", "GuildSearchGuest")
    character_id = db.create_character(
        9912, "SearchGuest", "pacto", "auralis", "bastion"
    )
    create_guild(db, leader, "Los Caminantes")

    marker = _guild_input_marker("search", character_id, 888)
    prompt = SimpleNamespace(
        from_user=SimpleNamespace(is_bot=True),
        text="Escribe el nombre o parte del nombre del gremio.\n" + marker,
        message_id=889,
    )
    bot = SimpleNamespace(
        edit_message_text=AsyncMock(return_value=True),
        delete_message=AsyncMock(return_value=True),
    )
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=9912, username="guild_search_guest", first_name="Guest"),
        chat=SimpleNamespace(id=9912, type="private"),
        reply_to_message=prompt,
        text="Caminantes",
        bot=bot,
        delete=AsyncMock(return_value=True),
        answer=AsyncMock(),
    )

    asyncio.run(receive_character_name(message, db))

    screen = bot.edit_message_text.await_args.kwargs
    assert "Los Caminantes" in screen["text"]
    callbacks = callback_values(screen["reply_markup"])
    assert f"guild:join:{character_id}:1:0" in callbacks
    bot.delete_message.assert_awaited_once()


def test_reply_not_required_when_guild_creation_prompt_is_pending(tmp_path):
    from community_systems import get_guild_text_input, set_guild_text_input

    db = GameDatabase(tmp_path / "guild-no-reply.sqlite3")
    db.initialize()
    db.upsert_user(9921, "no_reply_tester", "NoReplyTester")
    character_id = db.create_character(9921, "NoReplyHero", "pacto", "auralis", "bastion")
    set_guild_text_input(db, 9921, "create", character_id, 777, 778)

    bot = SimpleNamespace(
        edit_message_text=AsyncMock(return_value=True),
        delete_message=AsyncMock(return_value=True),
    )
    message = SimpleNamespace(
        from_user=SimpleNamespace(id=9921, username="no_reply_tester", first_name="Tester"),
        chat=SimpleNamespace(id=9921, type="private"),
        reply_to_message=None,
        text="Casa-Kitiatos",
        bot=bot,
        delete=AsyncMock(return_value=True),
        answer=AsyncMock(),
    )

    asyncio.run(receive_character_name(message, db))

    guild = get_guild_for_character(db, character_id)
    assert guild is not None and guild["name"] == "Casa-Kitiatos"
    assert get_guild_text_input(db, 9921) is None
    bot.edit_message_text.assert_awaited_once()


def test_community_menu_exposes_friends_guilds_referrals_and_events():
    values = callback_values(community_keyboard(99))
    assert "community:friends:99" in values
    assert "guild:open:99" in values
    assert "community:referral:99" in values
    assert "community:events:99" in values


def test_community_social_keyboards_use_button_callbacks():
    friends = callback_values(community_friends_keyboard(
        100, [{"telegram_id": 55, "first_name": "Invitado"}]
    ))
    referral = callback_values(community_referral_keyboard(100))
    events = callback_values(community_events_keyboard(
        100, [{"id": 7, "title": "Asalto", "participant_count": 2, "capacity": 20}], 1000
    ))
    assert "community:friendadd:100" in friends
    assert "community:friendaccept:100:55" in friends
    assert "community:referraladd:100" in referral
    assert "community:eventjoin:100:7" in events
