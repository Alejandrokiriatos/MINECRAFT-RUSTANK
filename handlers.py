from __future__ import annotations

import html
import re
import sqlite3

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from database import GameDatabase
from game_data import CLASSES, FACTIONS, RACES, get_class, get_race
from keyboards import (
    character_actions_keyboard, character_list_keyboard, class_keyboard,
    faction_keyboard, intro_keyboard, race_keyboard,
)
from story import FACTION_PROMPT, LORE_NOTE, PROLOGUE

router = Router()


def _faction_race_text(faction_id: str) -> str:
    faction = FACTIONS[faction_id]
    lines = [f"<b>{faction['name']}</b>", html.escape(faction["description"]), "", "<b>Razas disponibles:</b>"]
    for race in RACES[faction_id]:
        lines.append(f"• <b>{html.escape(race['name'])}</b> — {html.escape(race['description'])}\n  <i>{html.escape(race['talent'])}</i>")
    lines.append("\nElige la raza con la que quieres comenzar.")
    return "\n".join(lines)


def _class_text() -> str:
    lines = ["<b>Elige tu clase</b>", "Cada clase tendrá habilidades y dos ramas de talentos: combate y expediciones automáticas.", "", "<i>Estas diez clases son el catálogo candidato de esta primera versión; sus poderes definitivos y balance aún se están diseñando.</i>"]
    for item in CLASSES:
        lines.append(f"• <b>{html.escape(item['name'])}</b> ({html.escape(item['role'])}) — {html.escape(item['description'])}")
    return "\n".join(lines)


def _character_text(character: dict) -> str:
    faction = FACTIONS.get(character["faction_id"], {"name": character["faction_id"]})
    race = get_race(character["faction_id"], character["race_id"])
    cls = get_class(character["class_id"])
    race_name = race["name"] if race else character["race_id"]
    class_name = cls["name"] if cls else character["class_id"]
    return (
        f"<b>{html.escape(character['name'])}</b>\n"
        f"{html.escape(faction['name'])} · {html.escape(race_name)} · {html.escape(class_name)}\n"
        f"Nivel {character['level']} · Experiencia {character['xp']}\n\n"
        "Tu viaje comienza en el Refugio de los Caminos. Aquí recibirás tus primeras noticias y encargos."
    )


async def _show_characters(message: Message, db: GameDatabase, telegram_id: int) -> None:
    characters = db.list_characters(telegram_id)
    if not characters:
        await message.answer(PROLOGUE, reply_markup=intro_keyboard())
        return
    await message.answer(
        "<b>Tus personajes</b>\nSelecciona a quién quieres continuar controlando o crea otro héroe.",
        reply_markup=character_list_keyboard(characters),
    )


@router.message(CommandStart())
async def start(message: Message, db: GameDatabase) -> None:
    user = message.from_user
    if user is None:
        return
    db.upsert_user(user.id, user.username, user.first_name)
    await _show_characters(message, db, user.id)


@router.message(Command("personajes", "personaje", "menu"))
async def characters_command(message: Message, db: GameDatabase) -> None:
    if message.from_user:
        await _show_characters(message, db, message.from_user.id)


@router.message(Command("lore", "historia"))
async def lore_command(message: Message) -> None:
    await message.answer(PROLOGUE + "\n\n" + LORE_NOTE, reply_markup=intro_keyboard())


@router.message(Command("cancelar"))
async def cancel_command(message: Message, db: GameDatabase) -> None:
    if message.from_user:
        db.cancel_session(message.from_user.id)
    await message.answer("Creación cancelada. Tu progreso anterior no ha cambiado.")


@router.callback_query(F.data == "lore:show")
async def lore_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(PROLOGUE + "\n\n" + LORE_NOTE, reply_markup=intro_keyboard())


@router.callback_query(F.data == "intro:continue")
async def continue_intro(callback: CallbackQuery) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(FACTION_PROMPT, reply_markup=faction_keyboard())


@router.callback_query(F.data.startswith("faction:"))
async def choose_faction(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar tu cuenta.", show_alert=True)
        return
    faction_id = callback.data.split(":", 1)[1]
    if faction_id not in FACTIONS:
        await callback.answer("Esa facción no existe.", show_alert=True)
        return
    db.set_session(callback.from_user.id, "race", faction_id=faction_id)
    await callback.answer()
    await callback.message.answer(_faction_race_text(faction_id), reply_markup=race_keyboard(faction_id))


@router.callback_query(F.data.startswith("race:"))
async def choose_race(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar tu cuenta.", show_alert=True)
        return
    session = db.get_session(callback.from_user.id)
    race_id = callback.data.split(":", 1)[1]
    if not session or session["step"] != "race" or not session["faction_id"] or not get_race(session["faction_id"], race_id):
        await callback.answer("La selección caducó. Vuelve a elegir facción.", show_alert=True)
        return
    db.set_session(callback.from_user.id, "class", race_id=race_id)
    race = get_race(session["faction_id"], race_id)
    await callback.answer()
    await callback.message.answer(
        f"Has elegido <b>{html.escape(race['name'])}</b>.\n{html.escape(race['description'])}\n"
        f"<i>{html.escape(race['talent'])}</i>\n\n" + _class_text(),
        reply_markup=class_keyboard(),
    )


@router.callback_query(F.data.startswith("class:"))
async def choose_class(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar tu cuenta.", show_alert=True)
        return
    session = db.get_session(callback.from_user.id)
    class_id = callback.data.split(":", 1)[1]
    if not session or session["step"] != "class" or not session["faction_id"] or not session["race_id"] or not get_class(class_id):
        await callback.answer("La selección caducó. Vuelve a comenzar.", show_alert=True)
        return
    db.set_session(callback.from_user.id, "name", class_id=class_id)
    await callback.answer()
    await callback.message.answer(
        "<b>Elige el nombre de tu héroe</b>\nEscribe un nombre de 3 a 20 caracteres. "
        "Puedes usar letras, números, espacios y guiones.\n\nUsa /cancelar para detener la creación."
    )


@router.callback_query(F.data == "creation:cancel")
async def cancel_creation(callback: CallbackQuery, db: GameDatabase) -> None:
    db.cancel_session(callback.from_user.id)
    await callback.answer("Creación cancelada.")
    if callback.message:
        await callback.message.answer("La creación ha sido cancelada. Puedes comenzar otra vez con /start.")


@router.callback_query(F.data == "character:new")
async def new_character(callback: CallbackQuery, db: GameDatabase) -> None:
    db.set_session(callback.from_user.id, "faction")
    await callback.answer()
    if callback.message:
        await callback.message.answer(FACTION_PROMPT, reply_markup=faction_keyboard())


@router.callback_query(F.data == "character:list")
async def character_list(callback: CallbackQuery, db: GameDatabase) -> None:
    await callback.answer()
    if callback.message:
        await _show_characters(callback.message, db, callback.from_user.id)


@router.callback_query(F.data.startswith("char:"))
async def open_character(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.message:
        await callback.answer()
        return
    try:
        character_id = int(callback.data.split(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("No encontré ese personaje.", show_alert=True)
        return
    await callback.answer()
    await callback.message.answer(_character_text(character), reply_markup=character_actions_keyboard())


@router.message(F.text)
async def receive_character_name(message: Message, db: GameDatabase) -> None:
    if not message.from_user or not message.text:
        return
    session = db.get_session(message.from_user.id)
    if not session or session["step"] != "name":
        return
    name = message.text.strip()
    if not 3 <= len(name) <= 20 or not re.fullmatch(r"[\wÀ-ÿ -]+", name, flags=re.UNICODE) or not any(ch.isalnum() for ch in name):
        await message.answer("Ese nombre no es válido. Usa entre 3 y 20 caracteres: letras, números, espacios o guiones.")
        return
    if not all(session.get(key) for key in ("faction_id", "race_id", "class_id")):
        db.cancel_session(message.from_user.id)
        await message.answer("La creación se había quedado incompleta. Comienza de nuevo con /start.")
        return
    try:
        character_id = db.create_character(
            message.from_user.id, name, session["faction_id"], session["race_id"], session["class_id"]
        )
    except sqlite3.IntegrityError:
        await message.answer("Ese nombre ya está ocupado. Prueba con otro.")
        return
    character = db.get_character(character_id, message.from_user.id)
    await message.answer(
        "<b>Tu historia ha comenzado.</b>\n\n" + _character_text(character),
        reply_markup=character_actions_keyboard(),
    )
