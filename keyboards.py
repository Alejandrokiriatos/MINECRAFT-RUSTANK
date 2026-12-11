from __future__ import annotations
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from game_data import CLASSES, FACTIONS, RACES

def intro_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Comenzar mi historia", callback_data="intro:continue")],
        [InlineKeyboardButton(text="Leer el prólogo", callback_data="lore:show")],
    ])

def faction_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=FACTIONS["pacto"]["name"], callback_data="faction:pacto")],
        [InlineKeyboardButton(text=FACTIONS["legion"]["name"], callback_data="faction:legion")],
    ])

def race_keyboard(faction_id: str) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=r["name"], callback_data=f"race:{r['id']}")] for r in RACES[faction_id]]
    rows.append([InlineKeyboardButton(text="Volver a elegir facción", callback_data="intro:continue")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def class_keyboard() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=c["name"], callback_data=f"class:{c['id']}")] for c in CLASSES]
    rows.append([InlineKeyboardButton(text="Cancelar creación", callback_data="creation:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def character_list_keyboard(characters: list[dict]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"{ch['name']} · Nv. {ch['level']}", callback_data=f"char:{ch['id']}")] for ch in characters]
    rows.append([InlineKeyboardButton(text="Crear otro personaje", callback_data="character:new")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def character_actions_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Historia", callback_data="lore:show")],
        [InlineKeyboardButton(text="Mis personajes", callback_data="character:list")],
    ])
