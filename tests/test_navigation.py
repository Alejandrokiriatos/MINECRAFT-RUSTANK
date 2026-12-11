from unittest.mock import AsyncMock

import pytest

from handlers import _render_screen
from keyboards import character_actions_keyboard, lore_keyboard


def callback_data(markup):
    return [
        button.callback_data
        for row in markup.inline_keyboard
        for button in row
    ]


def test_world_history_button_is_bound_to_the_existing_character():
    character_id = 421
    actions = callback_data(character_actions_keyboard(character_id))
    assert f"lore:show:{character_id}" in actions


def test_world_history_returns_to_the_same_character_without_creation_option():
    character_id = 421
    history = callback_data(lore_keyboard(character_id))
    assert history == [f"char:{character_id}"]
    assert "intro:continue" not in history
    assert "character:new" not in history


def test_history_opened_without_character_context_returns_to_character_list():
    assert callback_data(lore_keyboard()) == ["character:list"]


@pytest.mark.asyncio
async def test_callback_navigation_edits_existing_message_instead_of_sending_another():
    message = AsyncMock()
    await _render_screen(
        message,
        "Nueva pantalla",
        reply_markup=None,
        edit=True,
    )
    message.edit_text.assert_awaited_once_with("Nueva pantalla", reply_markup=None)
    message.answer.assert_not_awaited()


@pytest.mark.asyncio
async def test_command_entry_can_still_send_a_new_screen_message():
    message = AsyncMock()
    await _render_screen(
        message,
        "Pantalla inicial",
        reply_markup=None,
        edit=False,
    )
    message.answer.assert_awaited_once_with("Pantalla inicial", reply_markup=None)
    message.edit_text.assert_not_awaited()
