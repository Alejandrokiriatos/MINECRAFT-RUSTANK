from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from game_data import FACTIONS, RACES, get_available_classes
from item_data import get_item


def intro_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🌟 Comenzar mi historia", callback_data="intro:continue")],
        [InlineKeyboardButton(text="📜 Leer el prólogo", callback_data="lore:show")],
    ])


def faction_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{FACTIONS['pacto']['icon']} {FACTIONS['pacto']['name']}", callback_data="faction:pacto")],
        [InlineKeyboardButton(text=f"{FACTIONS['legion']['icon']} {FACTIONS['legion']['name']}", callback_data="faction:legion")],
    ])


def race_keyboard(faction_id: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"{race['icon']} {race['name']}", callback_data=f"race:{race['id']}")]
        for race in RACES.get(faction_id, [])
    ]
    rows.append([InlineKeyboardButton(text="↩️ Volver a elegir facción", callback_data="intro:continue")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def class_keyboard(faction_id: str, race_id: str) -> InlineKeyboardMarkup:
    available = get_available_classes(faction_id, race_id)
    rows = [
        [InlineKeyboardButton(text=f"{item['icon']} {item['name']}", callback_data=f"class:{item['id']}")]
        for item in available
    ]
    rows.append([InlineKeyboardButton(text="✖️ Cancelar creación", callback_data="creation:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def character_list_keyboard(characters: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"🧙 {ch['name']} · Nv. {ch['level']}", callback_data=f"char:{ch['id']}")]
        for ch in characters
    ]
    rows.append([InlineKeyboardButton(text="➕ Crear otro personaje", callback_data="character:new")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def character_actions_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📜 Misiones", callback_data=f"quest:board:{character_id}")],
        [InlineKeyboardButton(text="🌞 Encargo diario", callback_data=f"daily:board:{character_id}")],
        [InlineKeyboardButton(text="✨ Árbol de talentos", callback_data=f"talent:board:{character_id}")],
        [InlineKeyboardButton(text="🧺 Profesiones", callback_data=f"profession:menu:{character_id}")],
        [InlineKeyboardButton(text="⚔️ Explorar y combatir", callback_data=f"fight:list:{character_id}")],
        [InlineKeyboardButton(text="🎒 Mochila", callback_data=f"item:bag:{character_id}")],
        [InlineKeyboardButton(text="🧰 Equipo", callback_data=f"item:equipment:{character_id}")],
        [InlineKeyboardButton(text="📖 Historia del mundo", callback_data="lore:show")],
        [InlineKeyboardButton(text="👥 Mis personajes", callback_data="character:list")],
    ])


def quest_accept_keyboard(character_id: int, quest_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📜 Aceptar misión", callback_data=f"quest:accept:{character_id}:{quest_id}")],
        [InlineKeyboardButton(text="↩️ Volver al tablón", callback_data=f"quest:board:{character_id}")],
    ])


def quest_board_keyboard(character_id: int, actions: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=label[:60], callback_data=callback_data)]
            for label, callback_data in actions]
    rows.append([InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def quest_investigate_keyboard(character_id: int, quest_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Investigar", callback_data=f"quest:investigate:{character_id}:{quest_id}")],
        [InlineKeyboardButton(text="📜 Diario de misiones", callback_data=f"quest:board:{character_id}")],
    ])


def quest_choice_keyboard(character_id: int, quest_id: str, choices: dict) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=label[:50], callback_data=f"quest:choice:{character_id}:{quest_id}:{choice_id}")]
            for choice_id, label in choices.items()]
    rows.append([InlineKeyboardButton(text="📜 Diario de misiones", callback_data=f"quest:board:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def quest_report_keyboard(character_id: int, quest_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Entregar la misión", callback_data=f"quest:report:{character_id}:{quest_id}")],
        [InlineKeyboardButton(text="📜 Diario de misiones", callback_data=f"quest:board:{character_id}")],
    ])


def inventory_keyboard(character_id: int, item_ids: list[str]) -> InlineKeyboardMarkup:
    rows = []
    for item_id in item_ids[:30]:
        item = get_item(item_id)
        if item and item.get("kind") != "material":
            rows.append([InlineKeyboardButton(
                text=f"⚔️ {item.get('name', item_id)[:35]}",
                callback_data=f"item:equip:{character_id}:{item_id}",
            )])
    rows.append([InlineKeyboardButton(text="🏦 Banco", callback_data=f"bank:open:{character_id}")])
    rows.append([InlineKeyboardButton(text="🧰 Equipo", callback_data=f"item:equipment:{character_id}")])
    rows.append([InlineKeyboardButton(text="↩️ Volver", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def profession_menu_keyboard(character_id: int, learned_ids: list[str], available_ids: list[str]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(
            text=f"📖 {PROFESSIONS[profession_id]['name']}",
            callback_data=f"profession:view:{character_id}:{profession_id}",
        )]
        for profession_id in learned_ids if profession_id in PROFESSIONS
    ]
    rows.extend(
        [[InlineKeyboardButton(
            text=f"➕ Aprender {PROFESSIONS[profession_id]['name']}",
            callback_data=f"profession:learn:{character_id}:{profession_id}",
        )]]
        for profession_id in available_ids if profession_id in PROFESSIONS
    )
    rows.append([InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def profession_nodes_keyboard(character_id: int, profession_id: str, nodes: list[dict], skill_level: int) -> InlineKeyboardMarkup:
    rows = []
    for node in nodes:
        if int(node["required_skill"]) > skill_level:
            continue
        rows.append([InlineKeyboardButton(
            text=f"🧺 {node['display_name'][:32]} · Hab. {node['required_skill']}",
            callback_data=f"profession:gather:{character_id}:{node['node_id']}",
        )])
    rows.append([InlineKeyboardButton(text="↩️ Volver a profesiones", callback_data=f"profession:menu:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def equipment_keyboard(character_id: int, slots: list[str]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=f"Quitar: {slot}", callback_data=f"item:unequip:{character_id}:{slot}")]
            for slot in slots]
    rows.append([InlineKeyboardButton(text="🎒 Mochila", callback_data=f"item:bag:{character_id}")])
    rows.append([InlineKeyboardButton(text="↩️ Volver", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def bank_keyboard(character_id: int, rows: list[dict], in_bank: bool = False) -> InlineKeyboardMarkup:
    action = "withdraw" if in_bank else "deposit"
    buttons = [[InlineKeyboardButton(text=f"{'📤 Retirar' if in_bank else '📥 Depositar'}: {row['item_id']} ×{row['quantity']}",
                                     callback_data=f"bank:{action}:{character_id}:{row['item_id']}:{row['quantity']}")]
               for row in rows[:12]]
    buttons.append([InlineKeyboardButton(text="🎒 Mochila", callback_data=f"item:bag:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def fight_keyboard(character_id: int, enemy_ids: list[str]) -> InlineKeyboardMarkup:
    from combat_data import ENEMIES
    rows = [
        [InlineKeyboardButton(
            text=f"{'👑 ' if ENEMIES[enemy_id].get('rank') == 'boss' else '⚠️ ' if ENEMIES[enemy_id].get('rank') == 'elite' else ''}{ENEMIES[enemy_id]['icon']} {ENEMIES[enemy_id]['name']} · Nv. {ENEMIES[enemy_id]['level']}",
            callback_data=f"fight:start:{character_id}:{enemy_id}",
        )]
        for enemy_id in enemy_ids if enemy_id in ENEMIES
    ]
    rows.append([InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def battle_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚔️ Ataque básico", callback_data=f"battle:attack:{character_id}")],
        [InlineKeyboardButton(text="✨ Técnica básica", callback_data=f"battle:skill:{character_id}")],
        [InlineKeyboardButton(text="📖 Habilidades de clase", callback_data=f"battle:abilities:{character_id}")],
        [InlineKeyboardButton(text="🏃 Huir del combate", callback_data=f"battle:flee:{character_id}")],
    ])


def daily_quest_keyboard(character_id: int, enemy_id: str, ready_to_claim: bool):
    rows = []
    if ready_to_claim:
        rows.append([InlineKeyboardButton(text="🎁 Reclamar recompensa", callback_data=f"daily:claim:{character_id}")])
    else:
        from combat_data import ENEMIES
        enemy = ENEMIES[enemy_id]
        rows.append([InlineKeyboardButton(
            text=f"⚔️ Cazar {enemy['name'][:30]}",
            callback_data=f"fight:start:{character_id}:{enemy_id}",
        )])
    rows.append([InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def ability_keyboard(character_id: int, abilities: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(
            text=f"✨ {ability['name'][:32]} · {ability['cooldown']}r",
            callback_data=f"battle:ability:{character_id}:{ability['id']}",
        )]
        for ability in abilities
    ]
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al combate",
        callback_data=f"fight:list:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def talent_board_keyboard(character_id: int, actions: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=label[:60], callback_data=callback_data)]
            for label, callback_data in actions]
    rows.append([InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
