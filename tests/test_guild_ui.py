from handlers import _decode_guild_input_marker, _guild_input_marker
from keyboards import guild_directory_keyboard, guild_menu_keyboard


def callback_values(markup):
    return [
        button.callback_data
        for row in markup.inline_keyboard
        for button in row
    ]


def test_guild_input_marker_keeps_protocol_data_invisible():
    marker = _guild_input_marker("create", 1, 129)
    visible = marker.replace("\u2063", "").replace("\u200b", "").replace("\u200c", "")
    assert visible == ""
    assert "GAMEANK_GUILD_INPUT" not in marker
    assert _decode_guild_input_marker(marker) == ("create", 1, 129)


def test_player_without_guild_can_create_or_search_for_one():
    values = callback_values(guild_menu_keyboard(45, None, []))
    assert "guild:create:45" in values
    assert "guild:directory:45:0" in values
    assert all(not value.startswith("/") for value in values)


def test_public_guild_directory_offers_join_search_and_pagination():
    guilds = [{"id": 9, "name": "Los Caminantes", "member_count": 7}]
    values = callback_values(
        guild_directory_keyboard(46, guilds, 2, has_next=True, has_previous=True)
    )
    assert "guild:join:46:9:2" in values
    assert "guild:directory:46:1" in values
    assert "guild:directory:46:3" in values
    assert "guild:search:46" in values
    assert "guild:open:46" in values
