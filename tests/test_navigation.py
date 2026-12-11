import asyncio

from handlers import _edit_message, _show_message
from keyboards import lore_keyboard


class FakeMessage:
    def __init__(self):
        self.edits = []
        self.answers = []

    async def edit_text(self, text, reply_markup=None):
        self.edits.append((text, reply_markup))

    async def answer(self, text, reply_markup=None):
        self.answers.append((text, reply_markup))


def callback_data(keyboard):
    return [
        button.callback_data
        for row in keyboard.inline_keyboard
        for button in row
    ]


def test_lore_for_selected_character_has_direct_return_without_restart():
    keyboard = lore_keyboard(456)
    actions = callback_data(keyboard)

    assert actions[0] == "char:456"
    assert "character:list" in actions
    assert "intro:continue" not in actions


def test_lore_for_user_with_existing_characters_returns_to_list_not_new_creation():
    keyboard = lore_keyboard(has_characters=True)
    actions = callback_data(keyboard)

    assert actions == ["character:list"]
    assert "intro:continue" not in actions


def test_lore_without_existing_character_can_begin_creation():
    actions = callback_data(lore_keyboard())
    assert actions == ["intro:continue"]


def test_edit_message_updates_the_current_message_instead_of_answering():
    message = FakeMessage()

    asyncio.run(_edit_message(message, "Ventana actualizada"))

    assert message.edits == [("Ventana actualizada", None)]
    assert message.answers == []


def test_navigation_render_uses_edit_mode_when_requested():
    message = FakeMessage()

    asyncio.run(_show_message(message, "Inventario", edit=True))

    assert message.edits == [("Inventario", None)]
    assert message.answers == []


def test_command_render_can_still_send_a_new_message():
    message = FakeMessage()

    asyncio.run(_show_message(message, "Respuesta a un comando", edit=False))

    assert message.edits == []
    assert message.answers == [("Respuesta a un comando", None)]
