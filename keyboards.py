from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from game_data import FACTIONS, RACES, get_available_classes
from item_data import get_item, SLOTS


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


CHARACTER_PAGE_SIZE = 10


def character_list_keyboard(
    characters: list[dict], page: int = 0
) -> InlineKeyboardMarkup:
    page_count = max(1, (len(characters) + CHARACTER_PAGE_SIZE - 1) // CHARACTER_PAGE_SIZE)
    page = max(0, min(int(page), page_count - 1))
    visible = characters[page * CHARACTER_PAGE_SIZE:(page + 1) * CHARACTER_PAGE_SIZE]
    rows = [
        [InlineKeyboardButton(text=f"🧙 {ch['name']} · Nv. {ch['level']}", callback_data=f"char:{ch['id']}")]
        for ch in visible
    ]
    if page_count > 1:
        navigation = []
        if page > 0:
            navigation.append(InlineKeyboardButton(
                text="⬅️ Anterior", callback_data=f"characters:page:{page - 1}"
            ))
        if page < page_count - 1:
            navigation.append(InlineKeyboardButton(
                text="Siguiente ➡️", callback_data=f"characters:page:{page + 1}"
            ))
        rows.append(navigation)
    rows.append([InlineKeyboardButton(text="➕ Crear otro personaje", callback_data="character:new")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def character_actions_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📜 Misiones", callback_data=f"quest:board:{character_id}")],
        [InlineKeyboardButton(text="🌞 Encargo diario", callback_data=f"daily:board:{character_id}")],
        [InlineKeyboardButton(text="✨ Árbol de talentos", callback_data=f"talent:board:{character_id}")],
        [InlineKeyboardButton(text="⚔️ Explorar y combatir", callback_data=f"fight:list:{character_id}")],
        [InlineKeyboardButton(text="🎒 Mochila", callback_data=f"item:bag:{character_id}")],
        [InlineKeyboardButton(text="🧰 Equipo", callback_data=f"item:equipment:{character_id}")],
        [InlineKeyboardButton(text="📖 Historia del mundo", callback_data=f"lore:show:{character_id}")],
        [InlineKeyboardButton(text="👥 Mis personajes", callback_data="character:list")],
        [InlineKeyboardButton(text="🤝 Comunidad", callback_data=f"community:open:{character_id}")],
    ])


def quest_accept_keyboard(character_id: int, quest_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📜 Aceptar misión", callback_data=f"quest:accept:{character_id}:{quest_id}")],
        [InlineKeyboardButton(text="↩️ Volver al tablón", callback_data=f"quest:board:{character_id}")],
    ])


def quest_board_keyboard(
    character_id: int, actions: list[tuple[str, str]], page: int = 0,
    page_count: int = 1,
) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=label[:60], callback_data=callback_data)]
            for label, callback_data in actions]
    if page_count > 1:
        navigation = []
        if page > 0:
            navigation.append(InlineKeyboardButton(
                text="⬅️ Anterior", callback_data=f"quest:board:{character_id}:{page - 1}"
            ))
        navigation.append(InlineKeyboardButton(text=f"Página {page + 1}/{page_count}", callback_data=f"quest:board:{character_id}:{page}"))
        if page + 1 < page_count:
            navigation.append(InlineKeyboardButton(
                text="Siguiente ➡️", callback_data=f"quest:board:{character_id}:{page + 1}"
            ))
        rows.append(navigation)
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


def inventory_keyboard(
    character_id: int, item_ids: list[str], page: int = 0, page_size: int = 12
) -> InlineKeyboardMarkup:
    page_size = max(1, int(page_size))
    page_count = max(1, (len(item_ids) + page_size - 1) // page_size)
    page = max(0, min(int(page), page_count - 1))
    start = page * page_size
    visible_ids = item_ids[start:start + page_size]
    rows = [
        [InlineKeyboardButton(
            text=(
                f"🔎 {(get_item(item_id) or {}).get('name', item_id)[:23]} · "
                f"⚔️+{int((get_item(item_id) or {}).get('attack', 0))} "
                f"🛡️+{int((get_item(item_id) or {}).get('defense', 0))}"
            ),
            callback_data=f"item:inspect:{character_id}:{page}:{item_id}",
        )]
        for item_id in visible_ids
    ]
    if page_count > 1:
        navigation = []
        if page > 0:
            navigation.append(InlineKeyboardButton(
                text="⬅️ Anterior",
                callback_data=f"item:page:{character_id}:{page - 1}",
            ))
        navigation.append(InlineKeyboardButton(
            text=f"Página {page + 1}/{page_count}",
            callback_data=f"item:page:{character_id}:{page}",
        ))
        if page + 1 < page_count:
            navigation.append(InlineKeyboardButton(
                text="Siguiente ➡️",
                callback_data=f"item:page:{character_id}:{page + 1}",
            ))
        rows.append(navigation)
    rows.append([InlineKeyboardButton(text="🏦 Banco", callback_data=f"bank:open:{character_id}")])
    rows.append([InlineKeyboardButton(text="🧰 Equipo", callback_data=f"item:equipment:{character_id}")])
    rows.append([InlineKeyboardButton(text="↩️ Volver", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def item_inspection_keyboard(
    character_id: int, page: int, item_id: str, *, can_equip: bool = True
) -> InlineKeyboardMarkup:
    rows = []
    if can_equip:
        rows.append([InlineKeyboardButton(
            text="✅ Equipar este objeto",
            callback_data=f"item:equip:{character_id}:{page}:{item_id}",
        )])
    rows.append([InlineKeyboardButton(
        text="⬅️ Volver a la mochila",
        callback_data=f"item:page:{character_id}:{page}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def equipment_keyboard(character_id: int, slots: list[str]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(
        text=f"Quitar: {SLOTS.get(slot, slot)}",
        callback_data=f"item:unequip:{character_id}:{slot}",
    )] for slot in slots]
    rows.append([InlineKeyboardButton(text="🎒 Mochila", callback_data=f"item:bag:{character_id}")])
    rows.append([InlineKeyboardButton(text="↩️ Volver", callback_data=f"char:{character_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def bank_keyboard(
    character_id: int, rows: list[dict], in_bank: bool = False,
    page: int = 0, page_size: int = 12,
) -> InlineKeyboardMarkup:
    action = "withdraw" if in_bank else "deposit"
    page_size = max(1, int(page_size))
    page_count = max(1, (len(rows) + page_size - 1) // page_size)
    page = max(0, min(int(page), page_count - 1))
    start = page * page_size
    visible = rows[start:start + page_size]
    buttons = [
        [InlineKeyboardButton(
            text=(
                f"{'📤' if in_bank else '📥'} "
                f"{((get_item(row['item_id']) or {}).get('name') or row['item_id'])[:38]} "
                f"×{row['quantity']}"
            ),
            callback_data=f"bank:{action}:{character_id}:{page}:{row['item_id']}:{row['quantity']}",
        )]
        for row in visible
    ]
    if page_count > 1:
        navigation = []
        mode = "withdraw" if in_bank else "deposit"
        if page > 0:
            navigation.append(InlineKeyboardButton(
                text="⬅️ Anterior",
                callback_data=f"bank:page:{character_id}:{mode}:{page - 1}",
            ))
        navigation.append(InlineKeyboardButton(
            text=f"Página {page + 1}/{page_count}",
            callback_data=f"bank:page:{character_id}:{mode}:{page}",
        ))
        if page + 1 < page_count:
            navigation.append(InlineKeyboardButton(
                text="Siguiente ➡️",
                callback_data=f"bank:page:{character_id}:{mode}:{page + 1}",
            ))
        buttons.append(navigation)
    buttons.append([InlineKeyboardButton(text="🎒 Mochila", callback_data=f"item:bag:{character_id}")])
    buttons.append([InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")])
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


def battle_recovery_keyboard(character_id: int) -> InlineKeyboardMarkup:
    """Permite cerrar con seguridad un combate cuyo enemigo ya no existe."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏃 Cerrar encuentro antiguo", callback_data=f"battle:flee:{character_id}")],
        [InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")],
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


def talent_board_keyboard(
    character_id: int, actions: list[tuple[str, str]], branch_id: str = "combat"
) -> InlineKeyboardMarkup:
    rows = [[
        InlineKeyboardButton(
            text=("⚔️ Combate ✓" if branch_id == "combat" else "⚔️ Combate"),
            callback_data=f"talent:board:{character_id}:c",
        ),
        InlineKeyboardButton(
            text=("🧭 Expedición ✓" if branch_id == "expedition" else "🧭 Expedición"),
            callback_data=f"talent:board:{character_id}:e",
        ),
    ]]
    rows.extend(
        [InlineKeyboardButton(text=label[:60], callback_data=callback_data)]
        for label, callback_data in actions
    )
    rows.append([
        InlineKeyboardButton(
            text="↩️ Volver al personaje",
            callback_data=f"char:{character_id}",
        )
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)



def lore_keyboard(character_id: int | None = None) -> InlineKeyboardMarkup:
    if character_id is not None:
        back = InlineKeyboardButton(
            text="↩️ Volver al personaje",
            callback_data=f"char:{character_id}",
        )
    else:
        back = InlineKeyboardButton(
            text="↩️ Volver a mis personajes",
            callback_data="intro:back",
        )
    return InlineKeyboardMarkup(inline_keyboard=[[back]])


def community_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👥 Amigos", callback_data=f"community:friends:{character_id}")],
        [InlineKeyboardButton(text="🏰 Gremios", callback_data=f"guild:open:{character_id}")],
        [InlineKeyboardButton(text="⚔️ Grupos y mazmorras", callback_data=f"community:group:{character_id}")],
        [InlineKeyboardButton(text="🏪 Mercado", callback_data=f"community:market:{character_id}")],
        [InlineKeyboardButton(text="🎟️ Referidos", callback_data=f"community:referral:{character_id}")],
        [InlineKeyboardButton(text="🎉 Eventos", callback_data=f"community:events:{character_id}")],
        [InlineKeyboardButton(text="🏆 Clasificaciones", callback_data=f"community:rankings:{character_id}")],
        [InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")],
    ])


def community_friends_keyboard(character_id: int, requests: list[dict]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(
        text=f"➕ Añadir amigo",
        callback_data=f"community:friendadd:{character_id}",
    )]]
    for request in requests[:15]:
        name = request.get("first_name") or request.get("username") or "Jugador"
        rows.append([InlineKeyboardButton(
            text=f"✅ Aceptar: {str(name)[:35]}",
            callback_data=f"community:friendaccept:{character_id}:{int(request['telegram_id'])}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver a Comunidad",
        callback_data=f"community:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def community_referral_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📝 Registrar código", callback_data=f"community:referraladd:{character_id}")],
        [InlineKeyboardButton(text="↩️ Volver a Comunidad", callback_data=f"community:open:{character_id}")],
    ])


def community_events_keyboard(character_id: int, events: list[dict], telegram_id: int) -> InlineKeyboardMarkup:
    rows = []
    for event in events[:10]:
        joined = bool(event.get("is_registered"))
        rows.append([InlineKeyboardButton(
            text=f"{'❌ Salir' if joined else '✅ Apuntarme'} · {str(event['title'])[:22]} · {int(event['participant_count'])}/{int(event['capacity'])}",
            callback_data=(
                f"community:eventleave:{character_id}:{int(event['id'])}"
                if joined else f"community:eventjoin:{character_id}:{int(event['id'])}"
            ),
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver a Comunidad",
        callback_data=f"community:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def community_group_keyboard(
    character_id: int, group: dict | None, invites: list[dict], friend_count: int
) -> InlineKeyboardMarkup:
    rows = []
    if group:
        rows.append([InlineKeyboardButton(
            text="👥 Invitar amigo",
            callback_data=f"community:groupinvite:{character_id}",
        )])
        rows.append([InlineKeyboardButton(
            text="🎭 Elegir función",
            callback_data=f"community:grouproles:{character_id}",
        )])
        rows.append([InlineKeyboardButton(
            text="💬 Chat del grupo",
            callback_data=f"community:groupchat:{character_id}",
        )])
        rows.append([InlineKeyboardButton(
            text="📜 Historial",
            callback_data=f"community:grouphistory:{character_id}",
        )])
        if int(group.get("leader_character_id", 0)) == int(character_id):
            rows.append([InlineKeyboardButton(
                text="🏰 Abrir mazmorras",
                callback_data=f"community:groupdungeons:{character_id}",
            )])
        rows.append([InlineKeyboardButton(
            text="🚪 Salir del grupo",
            callback_data=f"community:groupleave:{character_id}",
        )])
    else:
        rows.append([InlineKeyboardButton(
            text="➕ Crear grupo",
            callback_data=f"community:groupcreate:{character_id}",
        )])
        if friend_count:
            rows.append([InlineKeyboardButton(
                text="🤝 Invitar amigos",
                callback_data=f"community:groupinvite:{character_id}",
            )])
        for invite in invites[:10]:
            rows.append([InlineKeyboardButton(
                text=f"📨 Aceptar grupo #{int(invite['group_id'])}",
                callback_data=f"community:groupaccept:{character_id}:{int(invite['group_id'])}",
            )])
        rows.append([InlineKeyboardButton(
            text="🏰 Ver mazmorras",
            callback_data=f"community:groupdungeons:{character_id}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver a Comunidad",
        callback_data=f"community:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def community_group_invite_keyboard(character_id: int, friends: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for friend in friends[:20]:
        label = friend.get("username") or friend.get("first_name") or "Amigo"
        rows.append([InlineKeyboardButton(
            text=f"➕ {str(label)[:35]}",
            callback_data=f"community:groupinvitefriend:{character_id}:{int(friend['telegram_id'])}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al grupo",
        callback_data=f"community:group:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def community_group_roles_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛡️ Tanque", callback_data=f"community:grouprole:{character_id}:tank")],
        [InlineKeyboardButton(text="💚 Sanador", callback_data=f"community:grouprole:{character_id}:healer")],
        [InlineKeyboardButton(text="⚔️ Daño", callback_data=f"community:grouprole:{character_id}:damage")],
        [InlineKeyboardButton(text="✨ Apoyo", callback_data=f"community:grouprole:{character_id}:support")],
        [InlineKeyboardButton(text="↩️ Volver al grupo", callback_data=f"community:group:{character_id}")],
    ])


def community_market_keyboard(character_id: int, listings: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for listing in listings[:12]:
        rows.append([InlineKeyboardButton(
            text=f"🪙 Comprar #{int(listing['id'])} · {int(listing['price'])}",
            callback_data=f"community:marketbuy:{character_id}:{int(listing['id'])}",
        )])
    rows.extend([
        [InlineKeyboardButton(text="📦 Vender objeto", callback_data=f"community:marketsell:{character_id}")],
        [InlineKeyboardButton(text="↩️ Volver a Comunidad", callback_data=f"community:open:{character_id}")],
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def community_market_items_keyboard(character_id: int, items: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for row in items[:30]:
        rows.append([InlineKeyboardButton(
            text=f"📦 {str(row['item_id'])[:25]} ×{int(row['quantity'])}",
            callback_data=f"community:marketsellitem:{character_id}:{str(row['item_id'])}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al mercado",
        callback_data=f"community:market:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def community_rankings_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Jugadores", callback_data=f"community:rankingplayers:{character_id}")],
        [InlineKeyboardButton(text="🏰 Gremios", callback_data=f"community:rankingguilds:{character_id}")],
        [InlineKeyboardButton(text="↩️ Volver a Comunidad", callback_data=f"community:open:{character_id}")],
    ])


def guild_events_keyboard(character_id: int, guild: dict, events: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    if guild.get("member_role") in ("leader", "officer"):
        rows.append([InlineKeyboardButton(
            text="➕ Crear evento del gremio",
            callback_data=f"guild:eventcreate:{character_id}",
        )])
    for event in events[:10]:
        joined = bool(event.get("is_registered"))
        rows.append([InlineKeyboardButton(
            text=f"{'❌ Salir' if joined else '✅ Unirme'} · {str(event['title'])[:22]}",
            callback_data=(
                f"guild:eventleave:{character_id}:{int(event['id'])}"
                if joined else f"guild:eventjoin:{character_id}:{int(event['id'])}"
            ),
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al gremio",
        callback_data=f"guild:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


GUILD_DIRECTORY_PAGE_SIZE = 8


def guild_menu_keyboard(
    character_id: int, guild: dict | None, invites: list[dict] | None = None
) -> InlineKeyboardMarkup:
    rows = []
    if guild:
        if guild.get("member_role") in ("leader", "officer"):
            rows.append([InlineKeyboardButton(
                text="🤝 Invitar a un amigo",
                callback_data=f"guild:invite:list:{character_id}",
            )])
        rows.extend([
            [InlineKeyboardButton(text="👥 Miembros", callback_data=f"guild:members:{character_id}")],
            [InlineKeyboardButton(text="💬 Chat del gremio", callback_data=f"guild:chat:{character_id}")],
            [InlineKeyboardButton(text="📅 Eventos del gremio", callback_data=f"guild:events:{character_id}")],
            [InlineKeyboardButton(text="📜 Historial del chat", callback_data=f"guild:history:{character_id}")],
            [InlineKeyboardButton(text="🚪 Abandonar gremio", callback_data=f"guild:leave:confirm:{character_id}")],
        ])
    else:
        rows.append([InlineKeyboardButton(
            text="🏰 Crear gremio",
            callback_data=f"guild:create:{character_id}",
        )])
        rows.append([InlineKeyboardButton(
            text="🔎 Buscar gremio",
            callback_data=f"guild:directory:{character_id}:0",
        )])
        for invite in (invites or [])[:20]:
            rows.append([InlineKeyboardButton(
                text=f"📨 Unirse: {str(invite.get('guild_name') or 'Gremio')[:35]}",
                callback_data=f"guild:accept:{character_id}:{int(invite['guild_id'])}",
            )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver a Comunidad",
        callback_data=f"community:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def guild_directory_keyboard(
    character_id: int,
    guilds: list[dict],
    page: int = 0,
    *,
    has_next: bool = False,
    has_previous: bool = False,
) -> InlineKeyboardMarkup:
    rows = []
    for guild in guilds:
        name = str(guild.get("name") or "Gremio")
        members = int(guild.get("member_count") or 0)
        rows.append([InlineKeyboardButton(
            text=f"➕ Unirme: {name[:20]} · {members}/30",
            callback_data=f"guild:join:{character_id}:{int(guild['id'])}:{max(0, int(page))}",
        )])
    navigation = []
    if has_previous:
        navigation.append(InlineKeyboardButton(
            text="⬅️ Anterior",
            callback_data=f"guild:directory:{character_id}:{max(0, int(page) - 1)}",
        ))
    if has_next:
        navigation.append(InlineKeyboardButton(
            text="Siguiente ➡️",
            callback_data=f"guild:directory:{character_id}:{max(0, int(page) + 1)}",
        ))
    if navigation:
        rows.append(navigation)
    rows.append([InlineKeyboardButton(
        text="🔍 Buscar por nombre",
        callback_data=f"guild:search:{character_id}",
    )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver",
        callback_data=f"guild:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def guild_friends_keyboard(character_id: int, friends: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for friend in friends[:30]:
        label = friend.get("username")
        if label:
            label = "@" + str(label).lstrip("@")
        else:
            label = str(friend.get("first_name") or "Amigo")
        rows.append([InlineKeyboardButton(
            text=f"➕ {label[:45]}",
            callback_data=f"guild:invite:{character_id}:{int(friend['telegram_id'])}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al gremio",
        callback_data=f"guild:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def guild_members_keyboard(character_id: int, members: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    labels = {"leader": "Líder", "officer": "Oficial", "member": "Miembro"}
    for member in members[:30]:
        name = str(member.get("name") or "Personaje")
        role = labels.get(str(member.get("role")), "Miembro")
        rows.append([InlineKeyboardButton(
            text=f"👤 {name[:28]} · {role}",
            callback_data=f"guild:member:{character_id}:{int(member['id'])}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al gremio",
        callback_data=f"guild:open:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def guild_member_actions_keyboard(
    character_id: int, actor_role: str, target: dict
) -> InlineKeyboardMarkup:
    rows = []
    target_id = int(target["id"])
    target_role = str(target.get("role", "member"))
    if actor_role == "leader" and target_role != "leader":
        new_role = "member" if target_role == "officer" else "officer"
        label = "⬇️ Degradar a miembro" if new_role == "member" else "⬆️ Promover a oficial"
        rows.append([InlineKeyboardButton(
            text=label,
            callback_data=f"guild:role:{character_id}:{target_id}:{new_role}",
        )])
    can_kick = (
        actor_role == "leader"
        or (actor_role == "officer" and target_role == "member")
    )
    if can_kick and target_role != "leader":
        rows.append([InlineKeyboardButton(
            text="🚫 Expulsar miembro",
            callback_data=f"guild:kick:confirm:{character_id}:{target_id}",
        )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver a miembros",
        callback_data=f"guild:members:{character_id}",
    )])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def guild_confirmation_keyboard(
    character_id: int, action: str, target_character_id: int | None = None
) -> InlineKeyboardMarkup:
    if action == "leave":
        confirm = f"guild:leave:yes:{character_id}"
        cancel = f"guild:open:{character_id}"
    else:
        if target_character_id is None:
            raise ValueError("Se necesita el personaje que se va a expulsar.")
        confirm = f"guild:kick:yes:{character_id}:{target_character_id}"
        cancel = f"guild:member:{character_id}:{target_character_id}"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Confirmar", callback_data=confirm)],
        [InlineKeyboardButton(text="↩️ Cancelar", callback_data=cancel)],
    ])


def guild_history_keyboard(character_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩️ Volver al gremio", callback_data=f"guild:open:{character_id}")],
    ])
