from __future__ import annotations

import html
import os
import re
import sqlite3
from types import SimpleNamespace
from datetime import datetime, timezone

from aiogram import BaseMiddleware, Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, ForceReply, InlineKeyboardButton, InlineKeyboardMarkup, Message

from database import GameDatabase, health_regeneration_amount
from admin_access import is_admin
from admin_system import (
    RESERVED_NAME_MESSAGE, account_admin_state, adjust_gold, adjust_item,
    can_use_reserved_name, effective_rank, grant_xp,
    has_permission, is_owner, is_suspended, list_admin_audit, set_rank,
    set_suspension,
)
from game_data import (
    MAX_CHARACTER_LEVEL, FACTIONS, RACES, get_available_classes, get_class,
    get_race, is_class_compatible,
)
from keyboards import (
    character_actions_keyboard, character_list_keyboard, CHARACTER_PAGE_SIZE, class_keyboard,
    faction_keyboard, intro_keyboard, race_keyboard, lore_keyboard, quest_accept_keyboard,
    quest_choice_keyboard, quest_investigate_keyboard, quest_report_keyboard,
    inventory_keyboard, item_inspection_keyboard, equipment_keyboard, bank_keyboard, fight_keyboard, battle_keyboard,
    battle_recovery_keyboard,
    community_keyboard, community_friends_keyboard, community_referral_keyboard,
    community_events_keyboard, guild_menu_keyboard, guild_directory_keyboard,
    GUILD_DIRECTORY_PAGE_SIZE, guild_friends_keyboard, guild_members_keyboard,
    guild_member_actions_keyboard, guild_confirmation_keyboard, guild_history_keyboard,
    quest_board_keyboard, daily_quest_keyboard, ability_keyboard, talent_board_keyboard,
    professions_keyboard,
)
from story import FACTION_PROMPT, LORE_NOTE, PROLOGUE
from web_auth import create_link_code
from quest_data import QUESTS
from item_data import ITEMS, RARITIES, SLOTS, STARTER_ITEMS, get_item
from combat_data import ENEMIES, available_enemies
from combat_engine import player_profile, resolve_turn, roll_drop, scaled_rewards
from daily_quest_data import build_daily_contract
from talent_data import (get_class_talents, talent_points_for_level,
                         describe_talent_effects)
from community_systems import (
    accept_friend, accept_group_invite, buy_market_listing, cancel_market_listing,
    claim_dungeon_rewards, save_dungeon_run, unclaimed_dungeon_rewards,
    create_group, create_market_listing, get_group_for_character,
    get_market_listings, get_referral_code, incoming_friend_requests,
    incoming_group_invites, invite_group_friend, leave_group, list_friends,
    register_referral, request_friend,
    accept_guild_invite, create_guild, get_guild_for_character,
    incoming_guild_invites, invite_guild_friend, leave_guild,
    list_public_guilds, join_public_guild,
    set_guild_text_input, get_guild_text_input, clear_guild_text_input,
    set_community_text_input, get_community_text_input, clear_community_text_input,
    list_community_events, create_community_event, join_community_event, close_community_event,
    post_guild_message, recent_guild_messages,
    set_guild_member_role, kick_guild_member,
    set_group_role, post_group_message, recent_group_messages,
    MARKET_NPC_MERCHANTS, NPC_DAILY_UNIT_LIMIT,
    get_npc_orders, npc_base_quote, npc_sales_today, sell_to_npc,
    guild_contribute_gold, guild_contribute_item, guild_withdraw_gold,
    guild_withdraw_item, get_guild_bank, create_guild_event, join_guild_event,
    cancel_guild_event, list_guild_events, guild_level_progress,
    guild_member_limit, guild_xp_for_next_level, set_guild_notice,
)

router = Router()


class SuspensionMiddleware(BaseMiddleware):
    """Una cuenta suspendida no juega ni usa botones hasta ser reactivada."""

    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        db = data.get("db")
        if user is not None and db is not None and is_suspended(db, user.id):
            text = (
                "⛔ Tu cuenta está suspendida temporalmente. "
                "Tu progreso se conserva; contacta con la administración del juego."
            )
            if isinstance(event, CallbackQuery) or hasattr(event, "data"):
                await event.answer(text, show_alert=True)
            elif getattr(getattr(event, "chat", None), "type", None) == "private":
                await event.answer(text)
            return None
        return await handler(event, data)


router.message.outer_middleware(SuspensionMiddleware())
router.callback_query.outer_middleware(SuspensionMiddleware())


async def _edit_screen(message: Message, text: str, reply_markup=None):
    """Actualiza la pantalla existente; devuelve el reemplazo si hubo que enviarlo."""
    if reply_markup is None:
        # También limpia los botones anteriores cuando una pantalla ya no tiene acciones.
        reply_markup = InlineKeyboardMarkup(inline_keyboard=[])
    try:
        await message.edit_text(text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        # Pulsar de nuevo una opción que ya está abierta no debe romper el menú.
        if "message is not modified" in str(exc).lower():
            return None
        # El menú pudo ser borrado o dejar de ser editable: se envía una
        # pantalla nueva en lugar de dejar el botón aparentemente muerto.
        return await message.answer(text, reply_markup=reply_markup)
    return None


async def _render_screen(
    message: Message, text: str, reply_markup=None, *, edit: bool = False
) -> None:
    if edit:
        await _edit_screen(message, text, reply_markup)
    else:
        await message.answer(text, reply_markup=reply_markup)


async def _edit_creation_screen(
    message: Message, db: GameDatabase, telegram_id: int, text: str, reply_markup=None
) -> None:
    """Edita el menú de creación y lo reemplaza si Telegram ya no permite editarlo."""
    sent = await _edit_screen(message, text, reply_markup)
    if sent is not None:
        db.set_session_menu_message(telegram_id, sent.chat.id, sent.message_id)


async def _edit_creation_prompt(message: Message, session: dict, text: str, reply_markup=None) -> Message | None:
    """Edita el único mensaje de creación; devuelve uno nuevo solo si el anterior ya no existe."""
    chat_id = session.get("menu_chat_id")
    message_id = session.get("menu_message_id")
    if chat_id and message_id:
        try:
            await message.bot.edit_message_text(
                chat_id=chat_id, message_id=message_id,
                text=text, reply_markup=reply_markup,
            )
            return None
        except TelegramBadRequest as exc:
            if "message is not modified" in str(exc).lower():
                return None
    return await message.answer(text, reply_markup=reply_markup)


async def _remove_name_input(message: Message) -> None:
    """Quita el texto del usuario antes de actualizar el menú y evitar saltos de scroll."""
    try:
        await message.delete()
    except TelegramBadRequest:
        pass


def _faction_race_text(faction_id: str) -> str:
    faction = FACTIONS[faction_id]
    lines = [
        f"<b>{faction['icon']} {html.escape(faction['name'])}</b>",
        html.escape(faction["description"]),
        "",
        "🧬 <b>Razas disponibles:</b>",
    ]
    for race in RACES[faction_id]:
        lines.append(
            f"{race['icon']} <b>{html.escape(race['name'])}</b> — "
            f"{html.escape(race['description'])}\n  <i>{html.escape(race['talent'])}</i>"
        )
    lines.append("\nElige la raza con la que quieres comenzar.")
    return "\n".join(lines)


def _class_text(faction_id: str, race_id: str) -> str:
    race = get_race(faction_id, race_id)
    available = get_available_classes(faction_id, race_id)
    if not race or not available:
        return "<b>⚠️ No hay clases disponibles para esta selección.</b>"
    lines = [
        f"<b>⚔️ Clases compatibles con {html.escape(race['name'])}</b>",
        "La tradición y la cultura de tu raza determinan qué caminos de combate puedes seguir.",
        "",
    ]
    for item in available:
        lines.append(
            f"{item['icon']} <b>{html.escape(item['name'])}</b> "
            f"({html.escape(item['role'])}) — {html.escape(item['description'])}"
        )
    lines.extend([
        "",
        f"🔒 Esta raza tiene {len(available)} clases disponibles. "
        "Las demás clases pertenecen a tradiciones que no encajan con su cultura o formación.",
        "<i>La matriz actual es una propuesta inicial y podrá ajustarse durante el balance.</i>",
    ])
    return "\n".join(lines)


def _character_text(
    character: dict, stats: dict | None = None, profile: dict | None = None,
    *, owner: bool = False,
) -> str:
    faction = FACTIONS.get(character["faction_id"], {"name": character["faction_id"], "icon": "⚑"})
    race = get_race(character["faction_id"], character["race_id"])
    cls = get_class(character["class_id"])
    race_name = race["name"] if race else character["race_id"]
    class_name = cls["name"] if cls else character["class_id"]
    level = int(character["level"])
    gold = max(0, int(character.get("gold", 0)))
    gold_text = f"{gold:,}".replace(",", ".")
    health_line = ""
    if stats:
        hp = max(0, int(stats["hp"]))
        max_hp = max(1, int(stats["max_hp"]))
        regen = health_regeneration_amount(max_hp)
        health_line = (
            f"❤️ Salud: <b>{min(hp, max_hp)}/{max_hp}</b>\n"
            f"⏳ Regeneración: <b>+{regen} salud/minuto</b> fuera de combate "
            "(también mientras estás desconectado).\n"
            "Vuelve a abrir esta ficha después de un rato para ver la salud recuperada.\n"
        )
    if level >= MAX_CHARACTER_LEVEL:
        progress_line = (
            f"📈 Nivel {level} · <b>Límite actual alcanzado ({MAX_CHARACTER_LEVEL})</b> · "
            f"{int(character['xp'])} XP acumulada para futuras expansiones"
        )
    else:
        progress_line = f"📈 Nivel {level} · Experiencia {int(character['xp'])}"
    equipment_hint = ""
    if profile and int(profile.get("equipment_piece_count", -1)) == 0:
        equipment_hint = (
            "\n🎒 <b>Tu kit inicial está en la mochila, todavía no equipado.</b> "
            "Abre Mochila, inspecciona una pieza y pulsa «Equipar» antes de combatir."
        )
    combat_line = ""
    if stats and profile:
        combat_line = (
            f"⚔️ Ataque: <b>{profile['attack']}</b> "
            f"(base {profile['base_attack']} + equipo {profile['equipment_attack_bonus']}) · "
            f"🛡️ Defensa: <b>{profile['defense']}</b> "
            f"(base {profile['base_defense']} + equipo {profile['equipment_defense_bonus']}"
            f" + talentos {profile['talent_defense_bonus']})."
        )
    owner_tag = " 👑 Owner" if owner else ""
    return (
        f"🧙 <b>{html.escape(character['name'])}</b>{owner_tag}\n"
        f"{faction.get('icon', '⚑')} {html.escape(faction['name'])} · "
        f"{html.escape(race_name)} · {html.escape(class_name)}\n"
        f"{progress_line}\n"
        f"💰 Oro disponible: <b>{gold_text}</b>\n"
        f"{health_line}\n"
        f"{combat_line}"
        f"{equipment_hint}\n"
        "🗺️ Tu viaje comienza en el Refugio de los Caminos. Aquí recibirás tus primeras noticias y encargos."
    )


def _main_menu_flags(db: GameDatabase, telegram_id: int) -> tuple[bool, bool]:
    """(es owner, ve botón Administración) según el rango de la cuenta."""
    rank = effective_rank(db, telegram_id)
    return rank == "owner", rank is not None


async def _show_characters(
    message: Message, db: GameDatabase, telegram_id: int, *,
    edit: bool = False, page: int = 0,
) -> None:
    characters = db.list_characters(telegram_id)
    if edit:
        # La pantalla de personajes pasa a ser el menú vigente, incluso si el
        # usuario volvió desde una lista antigua o desde otra pantalla.
        db.set_session_menu_message(
            telegram_id, message.chat.id, message.message_id
        )
    owner, show_admin = _main_menu_flags(db, telegram_id)
    if not characters:
        await _render_screen(
            message, PROLOGUE, intro_keyboard(show_admin=show_admin), edit=edit
        )
        return
    page_count = max(1, (len(characters) + CHARACTER_PAGE_SIZE - 1) // CHARACTER_PAGE_SIZE)
    page = max(0, min(int(page), page_count - 1))
    screen_text = (
        "<b>Tus personajes</b>\n"
        "Selecciona a quién quieres continuar controlando o crea otro héroe."
    )
    if page_count > 1:
        screen_text += f"\nPágina {page + 1}/{page_count} · {len(characters)} personajes"
    await _render_screen(
        message,
        screen_text,
        character_list_keyboard(
            characters, page=page, owner=owner, show_admin=show_admin
        ),
        edit=edit,
    )


async def _show_characters_from_command(
    message: Message, db: GameDatabase, telegram_id: int,
) -> None:
    """Reutiliza el último menú del usuario al ejecutar /start o /personajes."""
    characters = db.list_characters(telegram_id)
    owner, show_admin = _main_menu_flags(db, telegram_id)
    if not characters:
        screen_text, markup = PROLOGUE, intro_keyboard(show_admin=show_admin)
    else:
        page_count = max(1, (len(characters) + CHARACTER_PAGE_SIZE - 1) // CHARACTER_PAGE_SIZE)
        screen_text = (
            "<b>Tus personajes</b>\n"
            "Selecciona a quién quieres continuar controlando o crea otro héroe."
        )
        if page_count > 1:
            screen_text += f"\nPágina 1/{page_count} · {len(characters)} personajes"
        markup = character_list_keyboard(
            characters, page=0, owner=owner, show_admin=show_admin
        )

    session = db.get_session(telegram_id)
    if (
        session
        and session.get("menu_chat_id") is not None
        and session.get("menu_message_id") is not None
        and int(session["menu_chat_id"]) == int(message.chat.id)
    ):
        try:
            await message.bot.edit_message_text(
                chat_id=int(session["menu_chat_id"]),
                message_id=int(session["menu_message_id"]),
                text=screen_text,
                reply_markup=markup,
            )
            return
        except TelegramBadRequest as exc:
            if "message is not modified" in str(exc).lower():
                return
            # Telegram puede devolver distintos textos para mensajes borrados,
            # antiguos o que ya no admiten edición. Si la referencia guardada
            # falla por cualquier BadRequest, enviamos un menú nuevo y guardamos
            # su ID en vez de dejar /start sin respuesta.
            pass

    sent = await message.answer(screen_text, reply_markup=markup)
    db.set_session_menu_message(
        telegram_id, sent.chat.id, sent.message_id
    )


def _retarget_pending_inputs(
    db: GameDatabase, telegram_id: int, old_message_id: int, new_message_id: int
) -> None:
    """Apunta las entradas de texto pendientes al menú repuesto.

    Si un flujo deja al jugador esperando otra respuesta, su pantalla padre
    pasa a ser el menú nuevo; la entrada no se cancela ni se consume.
    """
    for table in ("community_text_inputs", "guild_text_inputs"):
        try:
            with db.connection() as conn:
                conn.execute(
                    f"UPDATE {table} SET parent_message_id=? "
                    "WHERE telegram_id=? AND parent_message_id=?",
                    (int(new_message_id), int(telegram_id), int(old_message_id)),
                )
        except sqlite3.OperationalError:
            # Tabla aún no creada en bases antiguas: no hay entrada que mover.
            pass


async def _repost_main_menu(message: Message, db: GameDatabase) -> bool:
    """Repone el menú como mensaje más reciente del chat privado.

    Envía un menú nuevo (lista de personajes, con sus botones) justo debajo
    del último mensaje y borra el menú anterior, para que el jugador
    siempre lo tenga en la mano sin duplicar menús.

    No se usa ``copy_message``: Telegram copia el texto pero no el teclado
    inline, así que el menú repuesto quedaba sin botones (error detectado
    por el propietario con ``/start``). El ID del menú viejo se captura
    antes de registrar el nuevo, para no borrar nunca el recién enviado.
    """
    user = getattr(message, "from_user", None)
    chat = getattr(message, "chat", None)
    if (
        user is None
        or getattr(user, "is_bot", False)
        or chat is None
        or getattr(chat, "type", None) != "private"
        or not getattr(message, "text", None)
    ):
        return False
    session = db.get_session(user.id)
    if session and session.get("step") not in (None, "idle"):
        # Creación de personaje en curso: su pantalla manda, no se interfiere.
        return False
    characters = db.list_characters(user.id)
    if not characters:
        return False

    # ID anterior capturado ANTES de enviar/registrar el menú nuevo.
    old_message_id = None
    if (
        session
        and session.get("menu_chat_id") is not None
        and session.get("menu_message_id") is not None
        and int(session["menu_chat_id"]) == int(chat.id)
    ):
        old_message_id = int(session["menu_message_id"])

    page_count = max(1, (len(characters) + CHARACTER_PAGE_SIZE - 1) // CHARACTER_PAGE_SIZE)
    screen_text = (
        "<b>Tus personajes</b>\n"
        "Selecciona a quién quieres continuar controlando o crea otro héroe."
    )
    if page_count > 1:
        screen_text += f"\nPágina 1/{page_count} · {len(characters)} personajes"
    owner, show_admin = _main_menu_flags(db, user.id)
    sent = await message.answer(
        screen_text,
        reply_markup=character_list_keyboard(
            characters, page=0, owner=owner, show_admin=show_admin
        ),
    )
    new_message_id = int(sent.message_id)
    db.set_session_menu_message(user.id, sent.chat.id, new_message_id)
    if old_message_id is not None and old_message_id != new_message_id:
        _retarget_pending_inputs(db, user.id, old_message_id, new_message_id)
        try:
            await message.bot.delete_message(
                chat_id=int(chat.id), message_id=old_message_id
            )
        except (TelegramBadRequest, TelegramForbiddenError):
            pass
    return True


class MenuRefreshMiddleware(BaseMiddleware):
    """Tras cada mensaje de texto del jugador, el menú queda abajo del todo.

    El mensaje se procesa primero como siempre (comando, respuesta a una
    entrada pedida, etc.) y solo después se repone el menú como mensaje más
    reciente. Los mensajes del propio bot no pasan por aquí, así que no hay
    bucles; un comando que ya muestra el menú (p. ej. /start) no lo
    duplica: la reposición envía un único menú nuevo con botones abajo y
    borra el anterior usando su ID capturado antes de registrar el nuevo.
    """

    async def __call__(self, handler, event, data):
        try:
            result = await handler(event, data)
        except Exception:
            db = data.get("db")
            if db is not None:
                try:
                    await _repost_main_menu(event, db)
                except Exception:
                    pass
            raise
        db = data.get("db")
        if db is not None:
            try:
                await _repost_main_menu(event, db)
            except Exception:
                # Reponer el menú nunca debe romper la respuesta ya dada.
                pass
        return result


router.message.middleware(MenuRefreshMiddleware())


@router.message(CommandStart())
async def start(message: Message, db: GameDatabase) -> None:
    user = message.from_user
    if user is None:
        return
    db.upsert_user(user.id, user.username, user.first_name)
    # /start vuelve al menú principal; una creación incompleta no debe seguir
    # capturando mensajes normales después de abandonar el asistente.
    db.cancel_session(user.id)
    await _show_characters_from_command(message, db, user.id)


@router.message(Command("personajes", "personaje", "menu"))
async def characters_command(message: Message, db: GameDatabase) -> None:
    if message.from_user:
        user = message.from_user
        db.upsert_user(user.id, user.username, user.first_name)
        db.cancel_session(user.id)
        await _show_characters_from_command(message, db, user.id)


@router.message(Command("lore", "historia"))
async def lore_command(message: Message) -> None:
    await message.answer(PROLOGUE + "\n\n" + LORE_NOTE, reply_markup=lore_keyboard())


HELP_TEXT = (
    "❓ <b>Ayuda de GAME ANK</b>\n\n"
    "<b>Tu personaje</b>\n"
    "/menu — tus personajes · /mochila — inventario · /talentos — árbol de talentos\n"
    "/combatir — explorar y combatir · /mazmorras — expediciones de cinco jugadores (nivel 1+)\n"
    "/profesiones — tus oficios (recolectar, despellejar y fabricar en la app)\n\n"
    "<b>Comunidad</b>\n"
    "/mercado — comprar y vender · /npc — mercado NPC de venta directa\n"
    "/grupo — tu grupo · /amigos — amistades\n"
    "/gremio — tu gremio · /evento — agenda de eventos · /referido — tu código\n"
    "/eventos_gremio — eventos de tu gremio · /banco_gremio — banco del gremio\n\n"
    "<b>Otros</b>\n"
    "/app — jugar en la aplicación web · /configuracion — tu cuenta\n"
    "/lore — historia del mundo\n"
    "/cancelar — cancelar lo que estés escribiendo\n\n"
    "Casi todo puede hacerse con los botones del menú de tu personaje."
)


@router.message(Command("ayuda", "help"))
async def help_command(message: Message) -> None:
    await message.answer(HELP_TEXT)


def _professions_text(db: GameDatabase, character: dict) -> str:
    """Resumen y guía breve de profesiones para Telegram (jugar es en la app)."""
    from profession_system import professions_view
    view = professions_view(db, character)
    lines = [
        "🛠️ <b>Profesiones</b> — máximo dos + Cocina gratis, desde nivel 1",
        "Cada héroe elige dos oficios; Cocina no ocupa hueco. Suben de "
        "habilidad al recolectar y fabricar (1→75 Aprendiz, 150 Oficial, "
        "225 Experto, 300 Maestro).",
        "",
    ]
    for prof in view["professions"]:
        if prof["learned"]:
            extra = ""
            if prof["skill"] >= prof["cap"] and prof["next_rank_cost"]:
                extra = f" · subir de rango: {prof['next_rank_cost']} oro"
            elif prof["skill"] < prof["cap"]:
                extra = " · sigue subiendo habilidad"
            lines.append(
                f"{prof['icon']} <b>{prof['name']}</b>: {prof['skill']}/{prof['cap']} "
                f"({prof['rank']}){extra}")
        else:
            lines.append(f"{prof['icon']} {prof['name']}: sin aprender")
    available = [n for n in view["nodes"] if n["available"]]
    if available:
        lines.append("\n⛏️ Puntos de recolección disponibles ahora: " +
                     ", ".join(n["name"] for n in available[:6]))
    elif view["nodes"]:
        lines.append("\n⛏️ Tus puntos de recolección están agotados o bloqueados; "
                     "vuelven en unos minutos.")
    pending = view.get("skinning_pending")
    if view["can_skin"]:
        lines.append(
            f"\n🐾 Cadáver reciente: <b>{pending['enemy_name']}</b> da "
            f"{pending['resource']}. Despelleja en la app (Explorar o Profesiones).")
    elif pending:
        lines.append(
            f"\n🐾 Derrotaste a <b>{pending['enemy_name']}</b>: aprende Desuello "
            "en la app para despellejarlo y aprovechar su recurso.")
    if view.get("active_buffs"):
        buffs = view["active_buffs"]
        lines.append(
            f"\n✨ Bonos activos: +{buffs['attack_bonus']} ataque, "
            f"+{buffs['defense_bonus']} defensa (quedan {buffs['minutes_left']} min).")
    lines.append(
        "\n<b>Dónde jugar:</b> abre la app (botón /app o «Abrir en la app») y "
        "entra en <b>Más → Profesiones</b>. Allí aprendes gratis, ves qué "
        "materiales te faltan, recolectas, despellejas con la guía por bestia "
        "y fabricas recetas. Los consumibles se usan desde la Mochila.")
    return "\n".join(lines)


@router.message(Command("profesiones"))
async def professions_command(message: Message, db: GameDatabase) -> None:
    """Resumen de profesiones; aprender/farmear/fabricar vive en la app."""
    if not message.from_user:
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    await message.answer(_professions_text(db, character))


@router.callback_query(F.data.startswith("prof:open:"))
async def professions_open(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.message:
        await callback.answer()
        return
    try:
        character_id = int(callback.data.split(":", 2)[2])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("No encontré ese personaje.", show_alert=True)
        return
    await callback.answer()
    await _edit_screen(callback.message, _professions_text(db, character),
                       reply_markup=professions_keyboard(character_id))


@router.message(Command("app"))
async def app_command(message: Message, db: GameDatabase) -> None:
    """Código de un solo uso para entrar en la app web con esta cuenta."""
    if not message.from_user:
        return
    if message.chat.type != "private":
        await message.answer(
            "📱 Pídeme el código de la app en el chat privado con el bot, "
            "para que nadie más lo vea.")
        return
    db.upsert_user(message.from_user.id, message.from_user.username,
                   message.from_user.first_name)
    code = create_link_code(db, message.from_user.id)
    base = os.getenv("RENDER_EXTERNAL_URL", "https://game-ank.onrender.com").rstrip("/")
    await message.answer(
        "📱 <b>App de GAME ANK</b>\n\n"
        f"1. Abre {base}/app en tu teléfono.\n"
        f"2. Escribe este código: <code>{code}</code>\n\n"
        "El código vale 10 minutos y solo sirve una vez. "
        "Entrarás con tu misma cuenta y tus mismos personajes. "
        "No compartas el código con nadie.")


@router.message(Command("configuracion", "configuración", "cuenta"))
async def settings_command(message: Message, db: GameDatabase) -> None:
    """Gestión de cuenta: vive en la app (correo, contraseña, sesiones)."""
    if not message.from_user:
        return
    if message.chat.type != "private":
        await message.answer(
            "⚙️ La configuración de tu cuenta se gestiona en privado: "
            "escríbeme por el chat privado con el bot.")
        return
    db.upsert_user(message.from_user.id, message.from_user.username,
                   message.from_user.first_name)
    code = create_link_code(db, message.from_user.id)
    base = os.getenv("RENDER_EXTERNAL_URL", "https://game-ank.onrender.com").rstrip("/")
    await message.answer(
        "⚙️ <b>Configuración de tu cuenta</b>\n\n"
        "En la app, en <b>Más → Configuración</b>, puedes enlazar tu Gmail, "
        "cambiar tu contraseña y tu correo, y ver o cerrar tus sesiones.\n\n"
        f"1. Abre {base}/app en tu teléfono.\n"
        f"2. Entra con este código: <code>{code}</code>\n\n"
        "El código vale 10 minutos y solo sirve una vez. "
        "No lo compartas con nadie.")


@router.callback_query(F.data.startswith("help:open:"))
async def help_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int((callback.data or "").rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not callback.from_user or not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _edit_screen(
            callback.message, HELP_TEXT,
            InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")
            ]]),
        )


@router.message(Command("cancelar"))
async def cancel_command(message: Message, db: GameDatabase) -> None:
    cancelled = []
    if message.from_user:
        if get_community_text_input(db, message.from_user.id):
            clear_community_text_input(db, message.from_user.id)
            cancelled.append("la entrada de Comunidad")
        if get_guild_text_input(db, message.from_user.id):
            clear_guild_text_input(db, message.from_user.id)
            cancelled.append("la entrada de gremio")
        session = db.get_session(message.from_user.id)
        db.cancel_session(message.from_user.id)
        if session and session.get("step") not in (None, "idle"):
            cancelled.append("la creación")
    if cancelled:
        await message.answer(
            "Cancelado: " + " y ".join(cancelled) + ". Tu progreso no ha cambiado."
        )
    else:
        await message.answer("No había nada en curso que cancelar. Usa /menu o /ayuda.")



def _admin_chunks(blocks: list[str], limit: int = 3800) -> list[str]:
    """Divide los informes por líneas para respetar el límite de Telegram."""
    chunks: list[str] = []
    current = ""
    for block in blocks:
        lines = block.splitlines() or [""]
        if current:
            lines.insert(0, "")
        for line in lines:
            candidate = f"{current}\n{line}" if current else line
            if len(candidate) > limit and current:
                chunks.append(current)
                current = line
            else:
                current = candidate
            if len(current) > limit:
                # Los informes actuales generan líneas cortas; no se corta una
                # etiqueta HTML a mitad porque Telegram rechazaría el mensaje.
                raise ValueError("Una línea del informe supera el límite de Telegram.")
    if current:
        chunks.append(current)
    return chunks


async def _deny_admin(message: Message, db: GameDatabase | None = None,
                      permission: str = "view") -> bool:
    """Admin solo en chat privado y con el permiso mínimo del rango."""
    if not message.chat or message.chat.type != "private":
        await message.answer(
            "⛔ Las funciones administrativas solo están disponibles en el chat privado con el bot."
        )
        return True
    if message.from_user:
        if db is not None and has_permission(db, message.from_user.id, permission):
            return False
        if db is None and is_admin(message.from_user.id):
            return False
    await message.answer("⛔ No tienes permiso para utilizar esta función.")
    return True


def _admin_idempotency_key(message: Message) -> str:
    chat_id = message.chat.id if message.chat else 0
    actor_id = message.from_user.id if message.from_user else 0
    return f"tg:{chat_id}:{message.message_id}:{actor_id}"


def _is_telegram_id_text(value: str) -> bool:
    return value.isascii() and value.isdigit() and 1 <= len(value) <= 19


def _split_admin_reason(text: str | None) -> tuple[str, str]:
    command, _, reason = (text or "").partition("|")
    return command.strip(), reason.strip()


_ADMIN_ERRORS = {
    "permission_denied": "Tu rango no permite esa acción.",
    "target_not_found": "No encontré esa cuenta.",
    "character_not_found": "No encontré ese personaje.",
    "reason_required": "Debes indicar un motivo tras |.",
    "reason_too_long": "El motivo es demasiado largo.",
    "invalid_rank": "Rango inválido: moderador, admin, superadmin, owner o ninguno.",
    "invalid_amount": "Cantidad inválida o fuera de los límites permitidos.",
    "insufficient_gold": "El personaje no tiene oro suficiente para ese retiro.",
    "insufficient_items": "El personaje no tiene objetos suficientes para ese retiro.",
    "unknown_item": "Ese objeto no existe en el catálogo.",
    "cannot_suspend_self": "No puedes suspenderte a ti mismo.",
    "cannot_adjust_self": "No puedes darte ni quitarte recompensas a ti mismo.",
    "cannot_change_own_rank": "No puedes cambiar tu propio rango.",
    "bootstrap_owner_immutable": "Esa cuenta es el owner de arranque (entorno privado) y no puede degradarse ni suspenderse desde el bot.",
    "bootstrap_superadmin_immutable": "Esa cuenta es el owner de arranque (entorno privado) y no puede degradarse ni suspenderse desde el bot.",
    "target_rank_too_high": "No puedes actuar sobre una cuenta de rango igual o superior.",
    "idempotency_conflict": "Esa acción ya se registró con otros datos.",
}


async def _answer_admin_result(message: Message, result: dict, success: str) -> None:
    if result.get("status") == "ok":
        await message.answer(f"✅ {success} Auditoría #{result['audit_id']}.")
    elif result.get("status") == "duplicate":
        await message.answer("ℹ️ Esa acción ya estaba aplicada; no se repitió.")
    elif result.get("status") == "already":
        await message.answer("ℹ️ La cuenta ya estaba en ese estado; no cambió nada.")
    else:
        await message.answer(
            "⛔ " + _ADMIN_ERRORS.get(result.get("code", ""), "No se pudo completar la acción.")
        )


def _admin_panel_text(rank: str | None) -> str:
    lines = [
        "<b>🛡️ Administración de GAME ANK</b>",
        f"Tu rango: <b>{html.escape(str(rank))}</b>",
        "/cuentas — cuentas y personajes.",
        "/cuenta ID_TELEGRAM — detalle, rango y estado.",
        "/suspender ID_TELEGRAM | motivo",
        "/reactivar ID_TELEGRAM | motivo",
    ]
    if rank in ("admin", "superadmin", "owner"):
        lines.extend([
            "/recompensa ID_PERSONAJE oro|xp CANTIDAD | motivo",
            "/recompensa ID_PERSONAJE objeto ID_OBJETO CANTIDAD | motivo",
            "/retiro ID_PERSONAJE oro CANTIDAD | motivo",
            "/retiro ID_PERSONAJE objeto ID_OBJETO CANTIDAD | motivo",
        ])
    if rank in ("superadmin", "owner"):
        lines.extend([
            "/rango ID_TELEGRAM moderador|admin|superadmin|owner|ninguno | motivo",
            "/auditoria — últimas acciones administrativas.",
        ])
    if rank == "owner":
        lines.append(
            "Como owner puedes usar la palabra ANK en nombres de personaje "
            "y de gremio; para el resto de jugadores está reservada."
        )
    lines.append("Toda acción exige motivo y queda auditada. Solo chat privado.")
    return "\n".join(lines)


@router.message(Command("admin"))
async def admin_command(message: Message, db: GameDatabase | None = None) -> None:
    if await _deny_admin(message, db, "view"):
        return
    rank = effective_rank(db, message.from_user.id) if db and message.from_user else "owner"
    await message.answer(_admin_panel_text(rank))


@router.callback_query(F.data == "admin:open")
async def admin_open_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    """Botón Administración del menú principal; revalida rango y chat."""
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    if callback.message.chat.type != "private":
        await callback.answer(
            "La administración solo está disponible en el chat privado con el bot.",
            show_alert=True,
        )
        return
    rank = effective_rank(db, callback.from_user.id)
    if rank is None:
        await callback.answer(
            "⛔ No tienes permiso para utilizar esta función.", show_alert=True
        )
        return
    await callback.answer()
    await _edit_screen(
        callback.message,
        _admin_panel_text(rank),
        InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(
                text="👥 Mis personajes", callback_data="character:list"
            )
        ]]),
    )


@router.message(Command("cuentas"))
async def accounts_command(message: Message, db: GameDatabase) -> None:
    if await _deny_admin(message, db, "view"):
        return
    accounts = db.get_accounts_report(activity_limit=0)
    if not accounts:
        await message.answer("Todavía no hay cuentas registradas.")
        return

    blocks = [f"<b>👥 Cuentas registradas: {len(accounts)}</b>"]
    for index, account in enumerate(accounts, start=1):
        username = (
            f"@{html.escape(str(account['username']))}"
            if account.get("username")
            else "<i>sin username</i>"
        )
        character_lines = []
        for character in account.get("characters", []):
            character_lines.append(
                "  • "
                f"<b>{html.escape(str(character.get('name', 'Sin nombre')))}</b> "
                f"(ID {int(character['id'])}) · Nv. {int(character.get('level', 1))} · "
                f"XP {int(character.get('xp', 0))} · Oro {int(character.get('gold', 0))}"
            )
        characters_text = "\n".join(character_lines) if character_lines else "  Sin personajes"
        blocks.append(
            f"<b>{index}. {username}</b>\n"
            f"ID Telegram: <code>{int(account['telegram_id'])}</code>\n"
            f"Personajes: {int(account.get('character_count', len(account.get('characters', []))))}\n"
            f"{characters_text}"
        )

    for chunk in _admin_chunks(blocks):
        await message.answer(chunk)


@router.message(Command("cuenta"))
async def account_command(message: Message, db: GameDatabase) -> None:
    if await _deny_admin(message, db, "view"):
        return

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not re.fullmatch(r"[0-9]+", parts[1].strip()):
        await message.answer("Uso: <code>/cuenta ID_TELEGRAM</code>")
        return
    target_id = int(parts[1].strip())
    accounts = db.get_accounts_report(activity_limit=0)
    account = next(
        (item for item in accounts if int(item["telegram_id"]) == target_id),
        None,
    )
    if account is None:
        await message.answer("No encontré una cuenta con ese ID.")
        return

    username = (
        f"@{html.escape(str(account['username']))}"
        if account.get("username")
        else "<i>sin username</i>"
    )
    blocks = [
        "<b>📄 Informe de cuenta</b>\n"
        f"Username: {username}\n"
        f"ID Telegram: <code>{target_id}</code>\n"
        f"Registrada: {html.escape(str(account.get('created_at', 'No disponible')))}\n"
        f"Última actividad: {html.escape(str(account.get('last_seen_at', 'No disponible')))}"
    ]
    admin_state = account_admin_state(db, target_id)
    blocks[0] += (
        f"\nRango: <b>{html.escape(str(admin_state['rank'] or 'sin rango'))}</b>"
        f"\nEstado: <b>{'suspendida' if admin_state['suspended'] else 'activa'}</b>"
    )
    for character in account.get("characters", []):
        stats = character.get("stats") or {}
        blocks.append(
            f"<b>🧙 {html.escape(str(character.get('name', 'Sin nombre')))}</b>\n"
            f"ID personaje: <code>{int(character['id'])}</code> · "
            f"Nivel {int(character.get('level', 1))} · "
            f"XP {int(character.get('xp', 0))} · Oro {int(character.get('gold', 0))}\n"
            f"Salud: {int(stats.get('hp', 0))}/{int(stats.get('max_hp', 0))} · "
            f"Ataque {int(stats.get('attack', 0))} · Defensa {int(stats.get('defense', 0))}\n"
            f"Inventario: {len(character.get('inventory', []))} tipos · "
            f"Banco: {len(character.get('bank', []))} tipos · "
            f"Misiones: {len(character.get('quests', []))}"
        )

    activity = db.get_account_activity(target_id, limit=20)
    if activity:
        activity_lines = []
        for event in activity:
            details = str(event.get("details") or "")
            if len(details) > 180:
                details = details[:177] + "..."
            activity_lines.append(
                f"• {html.escape(str(event.get('created_at', '')))} — "
                f"<b>{html.escape(str(event.get('event_type', 'evento')))}</b> "
                f"{html.escape(details)}"
            )
        blocks.append("<b>Actividad reciente</b>\n" + "\n".join(activity_lines))
    else:
        blocks.append("<b>Actividad reciente</b>\nSin eventos registrados.")

    for chunk in _admin_chunks(blocks):
        await message.answer(chunk)



@router.message(Command("rango"))
async def admin_rank_command(message: Message, db: GameDatabase) -> None:
    if await _deny_admin(message, db, "ranks"):
        return
    command, reason = _split_admin_reason(message.text)
    parts = command.split()
    if len(parts) != 3 or not _is_telegram_id_text(parts[1]):
        await message.answer("Uso: <code>/rango ID_TELEGRAM moderador|admin|superadmin|owner|ninguno | motivo</code>")
        return
    rank = None if parts[2].casefold() == "ninguno" else parts[2].casefold()
    result = set_rank(
        db, message.from_user.id, int(parts[1]), rank, reason,
        _admin_idempotency_key(message),
    )
    await _answer_admin_result(
        message, result,
        f"Rango de {parts[1]} actualizado a {rank or 'sin rango'}.",
    )


@router.message(Command("suspender", "reactivar"))
async def admin_suspension_command(message: Message, db: GameDatabase) -> None:
    if await _deny_admin(message, db, "suspend"):
        return
    command, reason = _split_admin_reason(message.text)
    parts = command.split()
    if len(parts) != 2 or not _is_telegram_id_text(parts[1]):
        await message.answer("Uso: <code>/suspender ID_TELEGRAM | motivo</code> o <code>/reactivar ID_TELEGRAM | motivo</code>")
        return
    suspended = parts[0].casefold().startswith("/suspender")
    result = set_suspension(
        db, message.from_user.id, int(parts[1]), suspended, reason,
        _admin_idempotency_key(message),
    )
    await _answer_admin_result(
        message, result,
        f"Cuenta {parts[1]} {'suspendida' if suspended else 'reactivada'}.",
    )


@router.message(Command("recompensa", "retiro"))
async def admin_economy_command(message: Message, db: GameDatabase) -> None:
    if await _deny_admin(message, db, "economy"):
        return
    command, reason = _split_admin_reason(message.text)
    parts = command.split()
    usage = (
        "Uso: <code>/recompensa ID_PERSONAJE oro|xp CANTIDAD | motivo</code>, "
        "<code>/recompensa ID_PERSONAJE objeto ID_OBJETO CANTIDAD | motivo</code> "
        "y equivalentes con <code>/retiro</code> para oro/objetos."
    )
    if len(parts) < 4 or not _is_telegram_id_text(parts[1]):
        await message.answer(usage)
        return
    reward = parts[0].casefold().startswith("/recompensa")
    character_id = int(parts[1])
    kind = parts[2].casefold()
    key = _admin_idempotency_key(message)
    actor_id = message.from_user.id
    try:
        if kind in ("oro", "xp") and len(parts) == 4:
            amount = int(parts[3])
            if amount <= 0:
                raise ValueError
            if kind == "oro":
                result = adjust_gold(
                    db, actor_id, character_id, amount if reward else -amount,
                    reason, key,
                )
                success = f"{'Recompensa' if reward else 'Retiro'} de {amount} monedas aplicado al personaje {character_id}."
            elif reward:
                result = grant_xp(db, actor_id, character_id, amount, reason, key)
                success = f"Recompensa de {amount} XP aplicada al personaje {character_id}."
            else:
                await message.answer("El XP no se retira; usa oro u objetos para retiros.")
                return
        elif kind == "objeto" and len(parts) == 5:
            amount = int(parts[4])
            if amount <= 0:
                raise ValueError
            result = adjust_item(
                db, actor_id, character_id, parts[3],
                amount if reward else -amount, reason, key,
            )
            success = (
                f"{'Entregados' if reward else 'Retirados'} {amount} × {parts[3]} "
                f"{'al' if reward else 'del'} personaje {character_id}."
            )
        else:
            await message.answer(usage)
            return
    except ValueError:
        await message.answer("La cantidad debe ser un número entero positivo.")
        return
    await _answer_admin_result(message, result, success)


@router.message(Command("auditoria"))
async def admin_audit_command(message: Message, db: GameDatabase) -> None:
    if await _deny_admin(message, db, "audit"):
        return
    entries = list_admin_audit(db, 15)
    if not entries:
        await message.answer("Todavía no hay acciones administrativas registradas.")
        return
    lines = ["<b>🧾 Auditoría administrativa reciente</b>"]
    for entry in entries:
        lines.append(
            f"#{entry['id']} · {html.escape(str(entry['created_at']))} · "
            f"<b>{html.escape(entry['action'])}</b> · actor {entry['actor_id']} → "
            f"cuenta {entry['target_telegram_id']} · personaje {entry['target_character_id']}\n"
            f"Motivo: {html.escape(entry['reason'])}\n"
            f"Antes: {html.escape(str(entry['before']))} · Después: {html.escape(str(entry['after']))}"
        )
    for chunk in _admin_chunks(lines):
        await message.answer(chunk)

@router.callback_query(F.data.startswith("lore:show"))
async def lore_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    character_id = None
    if len(parts) == 3:
        try:
            character_id = int(parts[2])
        except ValueError:
            await callback.answer("Personaje inválido.", show_alert=True)
            return
        if not db.get_character(character_id, callback.from_user.id):
            await callback.answer("Ese personaje no te pertenece.", show_alert=True)
            return
    elif len(parts) != 2:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        # Solo consulta narrativa. No inicia ni modifica la sesión de creación.
        await _edit_screen(
            callback.message,
            PROLOGUE + "\n\n" + LORE_NOTE,
            reply_markup=lore_keyboard(character_id),
        )


@router.callback_query(F.data == "intro:back")
async def intro_back(callback: CallbackQuery, db: GameDatabase) -> None:
    session = db.get_session(callback.from_user.id)
    if (
        session
        and session.get("step") in {"faction", "race", "class", "name"}
        and not _creation_menu_is_current(callback, session)
    ):
        await callback.answer(
            "Este menú pertenece a una creación anterior. Tu selección actual sigue intacta.",
            show_alert=True,
        )
        return
    db.cancel_session(callback.from_user.id)
    await callback.answer()
    if callback.message:
        await _show_characters(
            callback.message, db, callback.from_user.id, edit=True
        )


@router.callback_query(F.data == "intro:continue")
async def continue_intro(callback: CallbackQuery, db: GameDatabase) -> None:
    db.begin_character_creation(callback.from_user.id)
    if callback.message:
        # Vincula el mensaje antes del primer await para que un botón antiguo
        # no pueda aprovechar una sesión nueva todavía sin referencia.
        db.set_session_menu_message(
            callback.from_user.id, callback.message.chat.id, callback.message.message_id
        )
    await callback.answer()
    if callback.message:
        await _edit_creation_screen(
            callback.message, db, callback.from_user.id,
            FACTION_PROMPT, reply_markup=faction_keyboard(),
        )


@router.callback_query(F.data.startswith("faction:"))
async def choose_faction(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar tu cuenta.", show_alert=True)
        return
    faction_id = callback.data.split(":", 1)[1]
    session = db.get_session(callback.from_user.id)
    if (
        not session
        or session["step"] != "faction"
        or not _creation_menu_is_current(callback, session)
    ):
        await callback.answer(
            "Este menú de creación ya no está vigente. Comienza otra creación desde el menú de personajes.",
            show_alert=True,
        )
        return
    if faction_id not in FACTIONS:
        await callback.answer("Esa facción no existe.", show_alert=True)
        return
    advanced = db.advance_creation_session(
        callback.from_user.id, "faction", "race",
        faction_id=faction_id,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
    )
    if not advanced:
        await callback.answer(
            "La facción ya fue seleccionada. Usa el menú actualizado para continuar.",
            show_alert=True,
        )
        return
    await callback.answer()
    await _edit_creation_screen(
        callback.message, db, callback.from_user.id,
        _faction_race_text(faction_id), reply_markup=race_keyboard(faction_id),
    )


@router.callback_query(F.data.startswith("race:"))
async def choose_race(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar tu cuenta.", show_alert=True)
        return
    session = db.get_session(callback.from_user.id)
    race_id = callback.data.split(":", 1)[1]
    if (
        not session
        or session["step"] != "race"
        or not session["faction_id"]
        or not get_race(session["faction_id"], race_id)
        or not _creation_menu_is_current(callback, session)
    ):
        await callback.answer("La selección caducó o pertenece a un menú anterior. Vuelve a elegir facción.", show_alert=True)
        return
    advanced = db.advance_creation_session(
        callback.from_user.id, "race", "class",
        race_id=race_id,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
    )
    if not advanced:
        await callback.answer(
            "La raza ya fue seleccionada. Usa el menú actualizado para continuar.",
            show_alert=True,
        )
        return
    race = get_race(session["faction_id"], race_id)
    await callback.answer()
    await _edit_creation_screen(
        callback.message, db, callback.from_user.id,
        f"{race['icon']} Has elegido <b>{html.escape(race['name'])}</b>.\n"
        f"{html.escape(race['description'])}\n<i>{html.escape(race['talent'])}</i>\n\n"
        + _class_text(session["faction_id"], race_id),
        reply_markup=class_keyboard(session["faction_id"], race_id),
    )


@router.callback_query(F.data.startswith("class:"))
async def choose_class(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar tu cuenta.", show_alert=True)
        return
    session = db.get_session(callback.from_user.id)
    class_id = callback.data.split(":", 1)[1]
    if (
        not session
        or session["step"] != "class"
        or not session["faction_id"]
        or not session["race_id"]
        or not _creation_menu_is_current(callback, session)
    ):
        await callback.answer("La selección caducó o pertenece a un menú anterior. Vuelve a comenzar.", show_alert=True)
        return
    if not get_class(class_id) or not is_class_compatible(session["faction_id"], session["race_id"], class_id):
        await callback.answer("Esa clase no está disponible para tu raza.", show_alert=True)
        return
    advanced = db.advance_creation_session(
        callback.from_user.id, "class", "name",
        class_id=class_id,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
    )
    if not advanced:
        await callback.answer(
            "La clase ya fue seleccionada. Usa el menú actualizado para continuar.",
            show_alert=True,
        )
        return
    await callback.answer()
    await _edit_creation_screen(
        callback.message, db, callback.from_user.id,
        "<b>✍️ Elige el nombre de tu héroe</b>\nEscribe un nombre de 3 a 20 caracteres. "
        "Puedes usar letras, números, espacios y guiones.\n\nUsa /cancelar para detener la creación."
    )


@router.callback_query(F.data == "creation:cancel")
async def cancel_creation(callback: CallbackQuery, db: GameDatabase) -> None:
    session = db.get_session(callback.from_user.id)
    if (
        not session
        or session.get("step") not in {"faction", "race", "class", "name"}
        or not _creation_menu_is_current(callback, session)
    ):
        await callback.answer(
            "Este botón ya no pertenece a tu creación actual.",
            show_alert=True,
        )
        return
    db.cancel_session(callback.from_user.id)
    await callback.answer("Creación cancelada.")
    if callback.message:
        await _edit_screen(
            callback.message,
            "La creación ha sido cancelada. Puedes comenzar otra vez con /start.",
            reply_markup=lore_keyboard(),
        )


def _creation_menu_is_current(callback: CallbackQuery, session: dict) -> bool:
    """Rechaza botones de mensajes de creación anteriores al asistente actual."""
    message = callback.message
    if not message:
        return False
    chat_id = session.get("menu_chat_id")
    message_id = session.get("menu_message_id")
    # Compatibilidad con sesiones antiguas que todavía no guardaban referencia.
    if chat_id is None and message_id is None:
        return True
    if chat_id is None or message_id is None:
        return False
    try:
        return (
            int(chat_id) == int(message.chat.id)
            and int(message_id) == int(message.message_id)
        )
    except (AttributeError, TypeError, ValueError):
        return False


@router.callback_query(F.data == "character:new")
async def new_character(callback: CallbackQuery, db: GameDatabase) -> None:
    db.begin_character_creation(callback.from_user.id)
    if callback.message:
        db.set_session_menu_message(
            callback.from_user.id, callback.message.chat.id, callback.message.message_id
        )
    await callback.answer()
    if callback.message:
        await _edit_screen(callback.message,FACTION_PROMPT, reply_markup=faction_keyboard())


@router.callback_query(F.data == "character:list")
async def character_list(callback: CallbackQuery, db: GameDatabase) -> None:
    db.cancel_session(callback.from_user.id)
    await callback.answer()
    if callback.message:
        await _show_characters(callback.message, db, callback.from_user.id, edit=True)


@router.callback_query(F.data.startswith("characters:page:"))
async def character_page_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer("Página inválida.", show_alert=True)
        return
    try:
        page = int(parts[2])
    except (TypeError, ValueError):
        await callback.answer("Página inválida.", show_alert=True)
        return
    db.cancel_session(callback.from_user.id)
    characters = db.list_characters(callback.from_user.id)
    page_count = max(1, (len(characters) + CHARACTER_PAGE_SIZE - 1) // CHARACTER_PAGE_SIZE)
    if page < 0 or page >= page_count:
        await callback.answer("Esa página ya no existe.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _show_characters(
            callback.message, db, callback.from_user.id, edit=True, page=page
        )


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
    # Entrar a un héroe existente abandona cualquier creación incompleta:
    # mensajes posteriores no deben interpretarse como el nombre de otro héroe.
    db.cancel_session(callback.from_user.id)
    await callback.answer()
    stats = db.get_character_stats(character_id)
    profile = player_profile(db, character, stats=stats)
    await _edit_screen(
        callback.message,
        _character_text(
            character, stats, profile,
            owner=is_owner(db, callback.from_user.id),
        ),
        reply_markup=character_actions_keyboard(character_id),
    )


@router.message(Command("talentos"))
async def talents_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    characters = db.list_characters(message.from_user.id)
    if not characters:
        await message.answer("Primero crea un personaje con /start.")
        return
    await _show_talent_board(message, db, characters[0]["id"], message.from_user.id)


@router.message(F.text & ~F.text.startswith("/"))
async def receive_character_name(message: Message, db: GameDatabase) -> None:
    if not message.from_user or not message.text:
        return
    session = db.get_session(message.from_user.id)
    creating_name = bool(session and session.get("step") == "name")
    prompt_message = getattr(message, "reply_to_message", None)
    explicit_guild_reply = bool(
        prompt_message and prompt_message.from_user and prompt_message.from_user.is_bot
        and _decode_guild_input_marker(prompt_message.text or "")
    )
    # Una entrada social pendiente no debe robar el nombre de un personaje en
    # creación; solo una respuesta explícita al prompt de gremio tiene prioridad.
    if not creating_name or explicit_guild_reply:
        if await _handle_guild_text_input(message, db):
            return
    if not creating_name:
        return
    menu_chat_id = session.get("menu_chat_id")
    if menu_chat_id is not None and int(menu_chat_id) != int(message.chat.id):
        # La sesión pertenece al chat que contiene el menú de creación.
        return
    # Borra el mensaje entrante antes de actualizar el menú persistente.
    await _remove_name_input(message)
    name = message.text.strip()
    if not 3 <= len(name) <= 20 or not re.fullmatch(r"[\wÀ-ÿ -]+", name, flags=re.UNICODE) or not any(ch.isalnum() for ch in name):
        replacement = await _edit_creation_prompt(message, session, "Ese nombre no es válido. Usa entre 3 y 20 caracteres: letras, números, espacios o guiones.")
        if replacement:
            db.set_session_menu_message(message.from_user.id, replacement.chat.id, replacement.message_id)
        return
    if not can_use_reserved_name(db, message.from_user.id, name):
        replacement = await _edit_creation_prompt(
            message, session, "⛔ " + RESERVED_NAME_MESSAGE
        )
        if replacement:
            db.set_session_menu_message(message.from_user.id, replacement.chat.id, replacement.message_id)
        return
    if not all(session.get(key) for key in ("faction_id", "race_id", "class_id")):
        db.cancel_session(message.from_user.id)
        replacement = await _edit_creation_prompt(
            message, session,
            "La creación se había quedado incompleta. Comienza de nuevo con /start.",
        )
        if replacement:
            db.set_session_menu_message(
                message.from_user.id, replacement.chat.id, replacement.message_id
            )
        return
    try:
        character_id = db.create_character_from_session(
            message.from_user.id, name, session["faction_id"], session["race_id"], session["class_id"]
        )
    except ValueError:
        db.cancel_session(message.from_user.id)
        replacement = await _edit_creation_prompt(
            message, session,
            "La clase ya no es compatible con la raza seleccionada. Comienza de nuevo con /start.",
        )
        if replacement:
            db.set_session_menu_message(
                message.from_user.id, replacement.chat.id, replacement.message_id
            )
        return
    except sqlite3.IntegrityError:
        replacement = await _edit_creation_prompt(message, session, "Ese nombre ya está ocupado. Prueba con otro.")
        if replacement:
            db.set_session_menu_message(message.from_user.id, replacement.chat.id, replacement.message_id)
        return
    # Otro mensaje pudo completar la misma sesión mientras esta petición esperaba.
    # La sesión ya consumida no debe crear otro héroe ni sobrescribir la pantalla final.
    if character_id is None:
        return
    character = db.get_character(character_id, message.from_user.id)
    stats = db.get_character_stats(character_id)
    profile = player_profile(db, character, stats=stats)
    replacement = await _edit_creation_prompt(
        message, session,
        "<b>Tu historia ha comenzado.</b>\n\n" + _character_text(
            character, stats, profile, owner=is_owner(db, message.from_user.id)
        ),
        reply_markup=character_actions_keyboard(character_id),
    )
    if replacement:
        db.set_session_menu_message(
            message.from_user.id, replacement.chat.id, replacement.message_id
        )


# --- Encargo diario rotativo ---
@router.callback_query(F.data.startswith("daily:board:"))
async def daily_quest_board(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    day_key = datetime.now(timezone.utc).date().isoformat()
    daily = db.get_daily_quest(character_id, day_key)
    if not daily:
        contract = build_daily_contract(character["level"], day_key, character_id)
        if not contract:
            await callback.answer("Todavía no hay contratos calibrados para este nivel.", show_alert=True)
            return
        daily = db.assign_daily_quest(
            character_id, day_key, contract["quest_id"], contract["enemy_id"],
            contract["target_count"], contract["xp_reward"], contract["gold_reward"],
            contract["item_reward"],
        )
    if not daily:
        await callback.answer("No se pudo generar tu encargo de hoy.", show_alert=True)
        return
    enemy = ENEMIES.get(daily["enemy_id"])
    if not enemy:
        await callback.answer(
            "El objetivo de tu contrato fue retirado del catálogo. "
            "No se ha modificado tu personaje ni se han cobrado recompensas; "
            "el tablón se renovará al comenzar el próximo día UTC.",
            show_alert=True,
        )
        if callback.message:
            await _edit_screen(
                callback.message,
                "⚠️ <b>Contrato diario no disponible</b>\n\n"
                "El objetivo de este encargo ya no existe en el catálogo actual. "
                "Tu progreso y tus objetos se conservan; vuelve mañana para recibir "
                "un contrato actualizado.",
                reply_markup=character_actions_keyboard(character_id),
            )
        return
    await callback.answer()
    if not callback.message:
        return
    if daily["status"] == "completed":
        await _edit_screen(callback.message,
            f"🌞 <b>Contrato diario · {day_key}</b>\n\n"
            f"✅ Ya completaste el encargo de hoy: <b>{html.escape(enemy['name'])}</b>.\n"
            "El tablón renovará tu contrato al comenzar el próximo día UTC.",
            reply_markup=character_actions_keyboard(character_id),
        )
        return
    item_text = ""
    if daily["item_reward"]:
        item = get_item(daily["item_reward"])
        if item:
            item_text = f"\n🎁 Objeto adicional incluido: <b>{html.escape(item['name'])}</b>"
    complete = int(daily["progress"]) >= int(daily["target_count"])
    status = "🟢 Objetivo listo: reclama tu recompensa." if complete else "⚔️ Derrota al objetivo para avanzar."
    await _edit_screen(callback.message,
        f"🌞 <b>Contrato diario · {day_key}</b>\n"
        f"{enemy['icon']} <b>{html.escape(enemy['name'])}</b> · Nivel {enemy['level']} "
        f"· {'Élite' if enemy.get('rank') == 'elite' else 'Normal'}\n\n"
        f"Progreso: <b>{daily['progress']}/{daily['target_count']}</b>\n"
        f"Recompensa: +{daily['xp_reward']} XP · +{daily['gold_reward']} monedas"
        f"{item_text}\n\n{status}",
        reply_markup=daily_quest_keyboard(character_id, daily["enemy_id"], complete),
    )


@router.callback_query(F.data.startswith("daily:claim:"))
async def daily_quest_claim(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    day_key = datetime.now(timezone.utc).date().isoformat()
    claimed = db.claim_daily_quest(character_id, day_key)
    if not claimed:
        await callback.answer("El objetivo todavía no está completo o ya cobraste hoy.", show_alert=True)
        return
    updated = db.get_character(character_id, callback.from_user.id)
    item_text = ""
    if claimed["item_reward"]:
        item = get_item(claimed["item_reward"])
        if item:
            item_text = f"\n🎁 Objeto recibido: <b>{html.escape(item['name'])}</b>"
    level_text = f"\n🎉 ¡Has subido al nivel {updated['level']}!" if updated["level"] > character["level"] else ""
    await callback.answer("Recompensa diaria recibida.")
    if callback.message:
        await _edit_screen(callback.message,
            "✅ <b>Contrato diario completado</b>\n\n"
            f"🏆 +{claimed['xp_reward']} XP · +{claimed['gold_reward']} monedas"
            f"{item_text}{level_text}\n"
            "Vuelve mañana para recibir otro encargo.",
            reply_markup=character_actions_keyboard(character_id),
        )


# --- Tablón de misiones y cadena de niveles 1–10 ---
def _quest_is_unlocked(db: GameDatabase, character: dict, quest: dict) -> bool:
    if character["level"] < quest["level"]:
        return False
    for required_id in quest.get("prerequisites", []):
        required = db.get_quest(character["id"], required_id)
        if not required or required["status"] != "completed":
            return False
    return True


@router.callback_query(F.data.startswith("quest:board:"))
async def quest_board(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.message:
        await callback.answer()
        return
    parts = callback.data.split(":")
    try:
        character_id = int(parts[2])
        page = int(parts[3]) if len(parts) == 4 else 0
    except (IndexError, TypeError, ValueError):
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    if page < 0:
        await callback.answer("Página inválida.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    quest_ids = list(QUESTS)
    page_size = 8
    page_count = max(1, (len(quest_ids) + page_size - 1) // page_size)
    if page >= page_count:
        await callback.answer("Esa página ya no existe.", show_alert=True)
        return
    visible_quests = quest_ids[page * page_size:(page + 1) * page_size]
    quest_hub = ("Puesto de raíces · Bosque de Vaelora" if character["level"] >= 31 else "Puesto de las Salinas · Orveth" if character["level"] >= 21 else "Puesto de señales · Cuenca de Nhalor" if character["level"] >= 11 else "Refugio de los Caminos · Rutas de Aster")
    lines = [
        f"📜 <b>Tablón de encargos · {quest_hub}</b>",
        f"Héroe: {html.escape(character['name'])} · Nivel {character['level']}",
        "Los encargos se abren al cumplir el nivel y los capítulos previos.",
        f"Página {page + 1}/{page_count} · {len(quest_ids)} misiones en el diario.",
    ]
    actions: list[tuple[str, str]] = []
    for quest_id in visible_quests:
        quest = QUESTS[quest_id]
        progress = db.get_quest(character_id, quest_id)
        short_title = quest["title"][:24]
        if progress and progress["status"] == "completed":
            lines.append(f"\n✅ <b>{html.escape(quest['title'])}</b> — completada")
            continue
        if progress and progress["status"] == "active":
            if quest["type"] == "investigate":
                if progress["stage"] == 0:
                    lines.append(f"\n🟡 <b>{html.escape(quest['title'])}</b> — investigación pendiente")
                    actions.append((f"🔍 Investigar: {short_title}", f"quest:investigate:{character_id}:{quest_id}"))
                elif progress["stage"] == 1:
                    lines.append(f"\n🟡 <b>{html.escape(quest['title'])}</b> — tienes una decisión pendiente")
                    actions.append((f"➡️ Continuar: {short_title}", f"quest:continue:{character_id}:{quest_id}"))
                else:
                    lines.append(f"\n🟢 <b>{html.escape(quest['title'])}</b> — lista para entregar")
                    actions.append((f"✅ Entregar: {short_title}", f"quest:report:{character_id}:{quest_id}"))
            else:
                current = int(progress.get("progress", 0))
                required = int(quest["count"])
                lines.append(
                    f"\n⚔️ <b>{html.escape(quest['title'])}</b> — {current}/{required}\n"
                    f"   {html.escape(quest['objective'])}"
                )
                if current >= required:
                    actions.append((f"✅ Entregar: {short_title}", f"quest:report:{character_id}:{quest_id}"))
                else:
                    actions.append((f"⚔️ Cazar: {short_title}", f"quest:hunt:{character_id}:{quest_id}"))
            continue
        if not _quest_is_unlocked(db, character, quest):
            missing = next((required_id for required_id in quest.get("prerequisites", [])
                            if not (db.get_quest(character_id, required_id)
                                    and db.get_quest(character_id, required_id)["status"] == "completed")), None)
            if character["level"] < quest["level"]:
                lines.append(f"\n🔒 <b>{html.escape(quest['title'])}</b> — requiere nivel {quest['level']}")
            elif missing:
                prerequisite_title = QUESTS[missing]["title"]
                lines.append(f"\n🔒 <b>{html.escape(quest['title'])}</b> — completa «{html.escape(prerequisite_title)}»")
            continue
        lines.append(f"\n🆕 <b>{html.escape(quest['title'])}</b> — disponible · Nivel {quest['level']}")
        actions.append((f"📜 Aceptar: {short_title}", f"quest:accept:{character_id}:{quest_id}"))
    await callback.answer()
    await _edit_screen(callback.message, "\n".join(lines), reply_markup=quest_board_keyboard(
        character_id, actions, page=page, page_count=page_count
    ))


@router.callback_query(F.data.startswith("quest:accept:"))
async def quest_accept(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    quest_id = parts[3]
    character = db.get_character(character_id, callback.from_user.id)
    quest = QUESTS.get(quest_id)
    if not character or not quest or not _quest_is_unlocked(db, character, quest):
        await callback.answer("Esta misión todavía está bloqueada.", show_alert=True)
        return
    if not db.start_quest(character_id, quest_id):
        await callback.answer("Esta misión ya está iniciada o completada.", show_alert=True)
        return
    await callback.answer("Misión aceptada.")
    if callback.message:
        if quest["type"] == "investigate":
            await _edit_screen(callback.message,
                f"<b>{html.escape(quest['title'])}</b>\n\n{quest['accept']}",
                reply_markup=quest_investigate_keyboard(character_id, quest_id),
            )
        else:
            await _edit_screen(callback.message,
                f"<b>{html.escape(quest['title'])}</b>\n\n{quest['accept']}\n\n"
                f"🎯 <b>Objetivo:</b> {html.escape(quest['objective'])}",
                reply_markup=fight_keyboard(character_id, [quest["enemy_id"]]),
            )


@router.callback_query(F.data.startswith("quest:hunt:"))
async def quest_hunt(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    quest_id = parts[3]
    character = db.get_character(character_id, callback.from_user.id)
    progress = db.get_quest(character_id, quest_id)
    quest = QUESTS.get(quest_id)
    if not character or not quest or quest["type"] != "hunt" or not progress or progress["status"] != "active":
        await callback.answer("No tienes ese encargo de caza activo.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _edit_screen(callback.message,
            f"🎯 <b>{html.escape(quest['title'])}</b>\n"
            f"Progreso: {progress['progress']}/{quest['count']}\n"
            f"{html.escape(quest['objective'])}",
            reply_markup=fight_keyboard(character_id, [quest["enemy_id"]]),
        )


@router.callback_query(F.data.startswith("quest:investigate:"))
async def quest_investigate(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    quest_id = parts[3]
    character = db.get_character(character_id, callback.from_user.id)
    quest = QUESTS.get(quest_id)
    progress = db.get_quest(character_id, quest_id)
    if not character or not quest or quest["type"] != "investigate" or not progress or progress["status"] != "active" or progress["stage"] != 0:
        await callback.answer("No puedes avanzar esa investigación ahora.", show_alert=True)
        return
    if not db.set_quest_stage(character_id, quest_id, 1, expected_stage=0):
        await callback.answer("La investigación ya avanzó. Vuelve al tablón.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        choices = quest.get("choice_labels", {})
        await _edit_screen(callback.message,
            f"<b>{html.escape(quest['title'])}</b>\n\n{quest['investigate']}",
            reply_markup=quest_choice_keyboard(character_id, quest_id, choices),
        )


@router.callback_query(F.data.startswith("quest:continue:"))
async def quest_continue(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    quest_id = parts[3]
    character = db.get_character(character_id, callback.from_user.id)
    quest = QUESTS.get(quest_id)
    progress = db.get_quest(character_id, quest_id)
    if not character or not quest or quest["type"] != "investigate" or not progress or progress["status"] != "active" or progress["stage"] != 1:
        await callback.answer("No tienes una decisión pendiente.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _edit_screen(callback.message,
            f"<b>{html.escape(quest['title'])}</b>\n\n{quest['investigate']}",
            reply_markup=quest_choice_keyboard(character_id, quest_id, quest.get("choice_labels", {})),
        )


@router.callback_query(F.data.startswith("quest:choice:"))
async def quest_choice(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 5:
        await callback.answer("Elección inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    quest_id, choice_id = parts[3], parts[4]
    character = db.get_character(character_id, callback.from_user.id)
    quest = QUESTS.get(quest_id)
    progress = db.get_quest(character_id, quest_id)
    if (not character or not quest or quest["type"] != "investigate"
            or choice_id not in quest.get("choices", {})
            or not progress or progress["status"] != "active" or progress["stage"] != 1):
        await callback.answer("Esa elección ya no está disponible.", show_alert=True)
        return
    if not db.set_quest_stage(character_id, quest_id, 2, expected_stage=1):
        await callback.answer("Esa decisión ya fue registrada.", show_alert=True)
        return
    await callback.answer("Pista registrada.")
    if callback.message:
        await _edit_screen(callback.message,
            quest["choices"][choice_id] + "\n\nHas reunido las pruebas. Vuelve al refugio para informar.",
            reply_markup=quest_report_keyboard(character_id, quest_id),
        )


def _new_gear_reward_text(item_ids: list[str] | tuple[str, ...]) -> str:
    """Describe el equipo nuevo y explica cómo inspeccionarlo y equiparlo."""
    lines = []
    for item_id in item_ids:
        if get_item(item_id):
            lines.append(_item_line(item_id, 1))
    if not lines:
        return ""
    return (
        "\n🎁 <b>Equipo nuevo:</b>\n"
        + "\n".join(lines)
        + "\n\n🎒 Abre <b>Mochila</b>, inspecciona la pieza y pulsa "
          "«Equipar» para aplicar sus bonificaciones."
    )


@router.callback_query(F.data.startswith("quest:report:"))
async def quest_report(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    quest_id = parts[3]
    character = db.get_character(character_id, callback.from_user.id)
    quest = QUESTS.get(quest_id)
    progress = db.get_quest(character_id, quest_id)
    if not character or not quest or not progress or progress["status"] != "active":
        await callback.answer("No tienes esa misión activa.", show_alert=True)
        return
    if quest["type"] == "investigate" and progress["stage"] != 2:
        await callback.answer("Todavía no has reunido las pruebas.", show_alert=True)
        return
    if quest["type"] == "hunt" and int(progress["progress"]) < int(quest["count"]):
        await callback.answer("Aún te faltan enemigos por derrotar.", show_alert=True)
        return
    paid = db.complete_quest(
        character_id, quest_id, quest["xp"], quest["gold"], quest.get("items", []),
    )
    if not paid:
        await callback.answer("La recompensa ya fue entregada.", show_alert=True)
        return
    updated = db.get_character(character_id, callback.from_user.id)
    await callback.answer("Misión completada. Recompensa recibida.")
    if callback.message:
        reward_text = _new_gear_reward_text(quest.get("items", []))
        level_text = f"\n🎉 ¡Has subido al nivel {updated['level']}!" if updated["level"] > character["level"] else ""
        await _edit_screen(callback.message,
            f"✅ <b>Misión completada: {html.escape(quest['title'])}</b>\n\n"
            f"{quest['report']}\n\n"
            f"🏆 Recompensa: +{quest['xp']} XP · +{quest['gold']} monedas"
            f"{reward_text}{level_text}\n"
            f"Nivel actual: {updated['level']} · XP: {updated['xp']} · Oro: {updated['gold']}",
            reply_markup=character_actions_keyboard(character_id),
        )


# --- Inventario y equipo persistentes ---
def _item_line(
    item_id: str,
    quantity: int,
    equipped_by_slot: dict[str, str] | None = None,
) -> str:
    item = get_item(item_id)
    if not item:
        return f"Objeto desconocido ({html.escape(item_id)}) ×{quantity}"
    rarity_name, rarity_icon = RARITIES[item["rarity"]]
    slot = SLOTS[item["slot"]]
    stats = f"⚔️ +{item['attack']} · 🛡️ +{item['defense']}"

    current_id = (equipped_by_slot or {}).get(item["slot"])
    current_item = get_item(current_id) if current_id else None
    if current_item:
        attack_change = int(item["attack"]) - int(current_item["attack"])
        defense_change = int(item["defense"]) - int(current_item["defense"])
        comparison = (
            f"   Frente a {html.escape(current_item['name'])}: "
            f"⚔️ {attack_change:+d} · 🛡️ {defense_change:+d}"
        )
    else:
        comparison = (
            f"   Ranura vacía: ⚔️ +{item['attack']} · 🛡️ +{item['defense']}"
        )

    return (
        f"{rarity_icon} <b>{html.escape(item['name'])}</b> ×{quantity}\n"
        f"   {rarity_name} · {slot} · Nv. {item['level']} · {stats}\n"
        f"{comparison}"
    )


@router.message(Command("mochila", "inventario"))
async def bag_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    characters = db.list_characters(message.from_user.id)
    if not characters:
        await message.answer("Primero crea un personaje con /start.")
        return
    character = characters[0]
    await _show_bag(message, db, character["id"])


async def _show_bag(
    message: Message, db: GameDatabase, character_id: int, *,
    page: int = 0, edit: bool = False,
) -> None:
    rows = db.get_items(character_id)
    if not rows:
        await _render_screen(
            message, "🎒 Tu mochila está vacía.",
            inventory_keyboard(character_id, []), edit=edit,
        )
        return
    page_size = 12
    page_count = max(1, (len(rows) + page_size - 1) // page_size)
    page = max(0, min(int(page), page_count - 1))
    visible = rows[page * page_size:(page + 1) * page_size]
    equipped_by_slot = {
        row["slot"]: row["item_id"] for row in db.get_equipment(character_id)
    }
    lines = [
        "🎒 <b>Mochila</b>",
        "Pulsa el botón 🔎 de una pieza para inspeccionarla. Aquí puedes comparar "
        "directamente cuánto cambian el ataque y la defensa frente a lo que llevas.",
    ]
    if page_count > 1:
        lines.append(f"Página {page + 1}/{page_count} · {len(rows)} objetos distintos")
    lines.extend(
        _item_line(row["item_id"], row["quantity"], equipped_by_slot)
        for row in visible
    )
    await _render_screen(
        message,
        "\n\n".join(lines),
        inventory_keyboard(
            character_id, [row["item_id"] for row in rows], page=page,
            page_size=page_size,
        ),
        edit=edit,
    )


@router.callback_query(F.data.startswith("item:bag:"))
async def item_bag_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (AttributeError, IndexError, TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Personaje ajeno.", show_alert=True); return
    await callback.answer()
    if callback.message:
        await _show_bag(callback.message, db, character_id, edit=True)


@router.callback_query(F.data.startswith("item:page:"))
async def item_bag_page_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Página inválida.", show_alert=True)
        return
    try:
        character_id, page = int(parts[2]), int(parts[3])
    except (TypeError, ValueError):
        await callback.answer("Página inválida.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Personaje ajeno.", show_alert=True)
        return
    rows = db.get_items(character_id)
    page_count = max(1, (len(rows) + 11) // 12)
    if page < 0 or page >= page_count:
        await callback.answer("Esa página ya no existe.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _show_bag(callback.message, db, character_id, page=page, edit=True)


@router.callback_query(F.data.startswith("item:inspect:"))
async def item_inspection_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":") if isinstance(callback.data, str) else []
    if len(parts) != 5:
        await callback.answer("Solicitud de inspección inválida.", show_alert=True)
        return
    try:
        character_id, page = int(parts[2]), int(parts[3])
    except (TypeError, ValueError):
        await callback.answer("Personaje o página inválidos.", show_alert=True)
        return
    item_id = parts[4]
    character = db.get_character(character_id, callback.from_user.id)
    item = get_item(item_id)
    if not character or not item:
        await callback.answer("Objeto o personaje inválido.", show_alert=True)
        return

    inventory = db.get_items(character_id)
    owned_ids = {row["item_id"] for row in inventory}
    if item_id not in owned_ids:
        await callback.answer("Ese objeto ya no está en tu mochila.", show_alert=True)
        return
    page_count = max(1, (len(inventory) + 11) // 12)
    if page < 0:
        await callback.answer("Página inválida.", show_alert=True)
        return
    page = min(page, page_count - 1)

    equipped = db.get_equipment(character_id)
    current_entry = next(
        (row for row in equipped if row["slot"] == item["slot"]), None
    )
    current_item = get_item(current_entry["item_id"]) if current_entry else None
    stats = db.get_character_stats(character_id)
    profile = player_profile(db, character, stats=stats)

    old_attack = int(current_item["attack"]) if current_item else 0
    old_defense = int(current_item["defense"]) if current_item else 0
    preview_attack = profile["attack"] - old_attack + int(item["attack"])
    preview_defense = profile["defense"] - old_defense + int(item["defense"])
    attack_change = preview_attack - int(profile["attack"])
    defense_change = preview_defense - int(profile["defense"])

    rarity_name, rarity_icon = RARITIES[item["rarity"]]
    slot_name = SLOTS[item["slot"]]
    current_text = (
        f"{html.escape(current_item['name'])} "
        f"(⚔️ +{old_attack} · 🛡️ +{old_defense})"
        if current_item else "Espacio vacío"
    )
    lines = [
        f"{rarity_icon} <b>{html.escape(item['name'])}</b>",
        f"{rarity_name} · {slot_name} · Nivel requerido: {item['level']}",
        "",
        "<b>Estadísticas de esta pieza</b>",
        f"⚔️ Ataque: <b>+{item['attack']}</b>",
        f"🛡️ Defensa: <b>+{item['defense']}</b>",
        "",
        f"<b>Actualmente equipado en {slot_name}:</b>",
        current_text,
        f"Cambio al sustituirlo: ataque {attack_change:+d} · defensa {defense_change:+d}",
        "",
        "<b>Totales si equipas esta pieza</b>",
        f"⚔️ Ataque total: <b>{preview_attack}</b>",
        f"🛡️ Defensa total: <b>{preview_defense}</b>",
    ]
    can_equip = int(character["level"]) >= int(item["level"])
    if not can_equip:
        lines.extend([
            "",
            f"🔒 Necesitas nivel {item['level']} para equiparlo. Tu nivel actual es {character['level']}.",
        ])
    await callback.answer()
    if callback.message:
        await _edit_screen(
            callback.message,
            "\n".join(lines),
            reply_markup=item_inspection_keyboard(
                character_id, page, item_id, can_equip=can_equip
            ),
        )


@router.callback_query(F.data.startswith("item:equip:"))
async def item_equip_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) == 4:
        raw_character_id, raw_page, item_id = parts[2], "0", parts[3]
    elif len(parts) == 5:
        raw_character_id, raw_page, item_id = parts[2], parts[3], parts[4]
    else:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id, page = int(raw_character_id), int(raw_page)
    except (TypeError, ValueError):
        await callback.answer("Personaje u hoja inválidos.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    item = get_item(item_id)
    if not character or not item:
        await callback.answer("Objeto o personaje inválido.", show_alert=True); return
    if character["level"] < item["level"]:
        await callback.answer(f"Necesitas nivel {item['level']}.", show_alert=True); return
    if not db.equip_item(character_id, item_id, item["slot"], item["level"]):
        await callback.answer("No tienes ese objeto en la mochila.", show_alert=True); return
    await callback.answer("Objeto equipado.")
    if callback.message:
        await _show_bag(callback.message, db, character_id, page=page, edit=True)


def _equipment_screen_text(character: dict, stats: dict, profile: dict, equipped: list[dict]) -> str:
    lines = ["🧰 <b>Equipo equipado</b>"]
    if not equipped:
        lines.append("Todavía no llevas piezas equipadas.")
    else:
        for row in equipped:
            item = get_item(row["item_id"])
            if item:
                rarity_name, rarity_icon = RARITIES[item["rarity"]]
                lines.append(
                    f"\n<b>{SLOTS[row['slot']]}:</b> {html.escape(item['name'])}"
                    f"\n   {rarity_icon} {rarity_name} · Nv. {item['level']}"
                    f"\n   ⚔️ Ataque +{item['attack']} · 🛡️ Defensa +{item['defense']}"
                )
    lines.extend([
        "",
        "📊 <b>Estadísticas finales en combate</b>",
        f"⚔️ Ataque total: <b>{profile['attack']}</b> "
        f"(base {profile['base_attack']} + equipo {profile['equipment_attack_bonus']})",
        f"🛡️ Defensa total: <b>{profile['defense']}</b> "
        f"(base {profile['base_defense']} + equipo {profile['equipment_defense_bonus']} "
        f"+ talentos {profile['talent_defense_bonus']})",
    ])
    return "\n".join(lines)


@router.callback_query(F.data.startswith("item:equipment:"))
async def equipment_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (AttributeError, IndexError, TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Personaje ajeno.", show_alert=True)
        return
    equipped = db.get_equipment(character_id)
    stats = db.get_character_stats(character_id)
    profile = player_profile(db, character, stats=stats)
    await callback.answer()
    if callback.message:
        await _edit_screen(
            callback.message,
            _equipment_screen_text(character, stats, profile, equipped),
            reply_markup=equipment_keyboard(character_id, [r["slot"] for r in equipped]),
        )


@router.callback_query(F.data.startswith("item:unequip:"))
async def item_unequip_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True); return
    try:
        character_id = int(parts[2])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    slot = parts[3]
    if slot not in SLOTS:
        await callback.answer("Espacio de equipo inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Personaje ajeno.", show_alert=True); return
    if not db.unequip_item(character_id, slot):
        await callback.answer("Ese espacio está vacío.", show_alert=True); return
    await callback.answer("Objeto guardado en la mochila.")
    if callback.message:
        await equipment_callback_refresh(callback.message, db, character_id, character)


async def equipment_callback_refresh(
    message: Message, db: GameDatabase, character_id: int, character: dict
) -> None:
    equipped = db.get_equipment(character_id)
    stats = db.get_character_stats(character_id)
    profile = player_profile(db, character, stats=stats)
    await _edit_screen(
        message,
        _equipment_screen_text(character, stats, profile, equipped),
        reply_markup=equipment_keyboard(character_id, [r["slot"] for r in equipped]),
    )


async def _show_bank(
    message: Message, db: GameDatabase, character_id: int, *,
    in_bank: bool = False, page: int = 0,
) -> None:
    location = "bank_storage" if in_bank else "inventory"
    rows = db.get_items(character_id, location)
    page_size = 12
    page_count = max(1, (len(rows) + page_size - 1) // page_size)
    page = max(0, min(int(page), page_count - 1))
    visible = rows[page * page_size:(page + 1) * page_size]
    if not rows:
        content = (
            "🏦 El banco está vacío. Tus objetos están en la mochila."
            if in_bank else
            "🏦 El banco está abierto, pero tu mochila no contiene objetos para depositar."
        )
    else:
        title = "Tus objetos guardados" if in_bank else "Depositar objetos"
        content_lines = [f"🏦 <b>Banco · {title}</b>"]
        if page_count > 1:
            content_lines.append(
                f"Página {page + 1}/{page_count} · {len(rows)} objetos distintos"
            )
        content_lines.extend(
            f"• {html.escape((get_item(row['item_id']) or {}).get('name', row['item_id']))} ×{row['quantity']}"
            for row in visible
        )
        content = "\n".join(content_lines)
    await _edit_screen(
        message, content,
        reply_markup=bank_keyboard(
            character_id, rows, in_bank, page=page, page_size=page_size,
        ),
    )


@router.callback_query(F.data.startswith("bank:open:"))
async def bank_open(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Personaje ajeno.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _show_bank(callback.message, db, character_id)


@router.callback_query(F.data.startswith("bank:page:"))
async def bank_page_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 5 or parts[3] not in ("deposit", "withdraw"):
        await callback.answer("Página inválida.", show_alert=True)
        return
    try:
        character_id, page = int(parts[2]), int(parts[4])
    except (TypeError, ValueError):
        await callback.answer("Página inválida.", show_alert=True)
        return
    if page < 0 or not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Personaje o página inválidos.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _show_bank(
            callback.message, db, character_id,
            in_bank=parts[3] == "withdraw", page=page,
        )


@router.callback_query(F.data.startswith("bank:deposit:"))
async def bank_deposit(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    try:
        if len(parts) == 5:  # Compatibilidad con botones antiguos.
            character_id, page, item_id, quantity = int(parts[2]), 0, parts[3], int(parts[4])
        elif len(parts) == 6:
            character_id, page, item_id, quantity = int(parts[2]), int(parts[3]), parts[4], int(parts[5])
        else:
            raise ValueError
    except (TypeError, ValueError):
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    if page < 0 or not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Personaje ajeno o página inválida.", show_alert=True)
        return
    if not db.move_item(character_id, item_id, quantity, True):
        await callback.answer("Ya no tienes esa cantidad.", show_alert=True)
        return
    await callback.answer("Guardado en el banco.")
    if callback.message:
        await _show_bank(callback.message, db, character_id, in_bank=True, page=0)


@router.callback_query(F.data.startswith("bank:withdraw:"))
async def bank_withdraw(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    try:
        if len(parts) == 5:  # Compatibilidad con botones antiguos.
            character_id, page, item_id, quantity = int(parts[2]), 0, parts[3], int(parts[4])
        elif len(parts) == 6:
            character_id, page, item_id, quantity = int(parts[2]), int(parts[3]), parts[4], int(parts[5])
        else:
            raise ValueError
    except (TypeError, ValueError):
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    if page < 0 or not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Personaje ajeno o página inválida.", show_alert=True)
        return
    if not db.move_item(character_id, item_id, quantity, False):
        await callback.answer("Ya no tienes esa cantidad en el banco.", show_alert=True)
        return
    await callback.answer("Retirado a la mochila.")
    if callback.message:
        await _show_bank(callback.message, db, character_id, in_bank=True, page=page)


# --- Exploración y combate por turnos ---
async def _show_fight_menu(
    message: Message, db: GameDatabase, character_id: int, telegram_id: int, *,
    edit: bool = False,
) -> None:
    character = db.get_character(character_id, telegram_id)
    if not character:
        await _render_screen(
            message, "No pude encontrar ese personaje.",
            character_actions_keyboard(character_id), edit=edit,
        )
        return
    battle = db.get_battle(character_id)
    if battle and battle["status"] == "active":
        enemy = ENEMIES.get(battle["enemy_id"])
        if enemy:
            profile = player_profile(db, character)
            skill = profile["skill"]
            await _render_screen(
                message,
                f"⚔️ <b>Combate en curso: {enemy['icon']} {html.escape(enemy['name'])}</b>\n"
                f"Tu salud: <b>{battle['player_hp']}/{profile['max_hp']}</b>\n"
                f"Salud enemiga: <b>{battle['enemy_hp']}/{enemy['hp']}</b>\n"
                f"Ronda: {battle['round']} · Ataque: {profile['attack']} · Defensa: {profile['defense']}\n"
                f"Especial: <b>{html.escape(skill['name'])}</b> (disponible cada 3 rondas, comenzando en la 1).\n"
            f"🌿 La regeneración periódica está pausada durante el combate.",
                reply_markup=battle_keyboard(character_id),
                edit=edit,
            )
            return
        await _render_screen(
            message,
            "⚠️ <b>Encuentro antiguo no disponible</b>\n\n"
            "El enemigo guardado en este combate ya no está en el catálogo actual. "
            "Tu progreso y tu inventario se conservan. Puedes cerrar el encuentro: "
            "mantendrás la salud restante y no recibirás recompensas por este combate.",
            reply_markup=battle_recovery_keyboard(character_id),
            edit=edit,
        )
        return
    profile = player_profile(db, character)
    regen_amount = health_regeneration_amount(profile["max_hp"])
    health_lines = [
        f"❤️ Tu salud: <b>{profile['hp']}/{profile['max_hp']}</b>",
    ]
    if profile["hp"] < profile["max_hp"]:
        health_lines.append(
            f"🌿 Recuperas <b>+{regen_amount} salud</b> por cada minuto completo "
            "fuera de combate. El tiempo desconectado también cuenta."
        )
        health_lines.append(
            "La regeneración se pausa al combatir. Vuelve a abrir Explorar para actualizar tu salud."
        )
    else:
        health_lines.append(
            f"🌿 Salud completa. Fuera de combate recuperas +{regen_amount} salud por minuto."
        )
    choices = available_enemies(character["level"])
    if not choices:
        await _render_screen(
            message,
            "No hay criaturas disponibles en esta zona para tu nivel.\n\n"
            + "\n".join(health_lines),
            fight_keyboard(character_id, []), edit=edit,
        )
        return
    zone_title = ("Bosque de Vaelora · Explorar" if character["level"] >= 31 else "Salinas de Orveth · Explorar" if character["level"] >= 21 else "Cuenca de Nhalor · Explorar" if character["level"] >= 11 else "Senderos de Aster · Explorar")
    lines = [f"🗺️ <b>{zone_title}</b>",
             "Elige un encuentro. Los enemigos cercanos a tu nivel ofrecen mejores recompensas.",
             *health_lines]
    for _, enemy in choices:
        rank = enemy.get("rank", "normal")
        rank_mark = "👑 JEFE · " if rank == "boss" else "⚠️ ÉLITE · " if rank == "elite" else ""
        drops = enemy.get("drops", [])
        top_drops = sorted(drops, key=lambda entry: entry[1], reverse=True)[:3]
        loot_names = []
        for item_id, chance in top_drops:
            item = get_item(item_id)
            if item:
                loot_names.append(f"{html.escape(item['name'])} ({int(chance * 100)}%)")
        loot_text = ", ".join(loot_names) if loot_names else "Sin equipo conocido"
        lines.append(
            f"\n{rank_mark}{enemy['icon']} <b>{html.escape(enemy['name'])}</b> · Nivel {enemy['level']}\n"
            f"   ❤️ {enemy['hp']} · ⚔️ {enemy['attack']} · 🛡️ {enemy['defense']}\n"
            f"   Recompensa: {enemy['xp']} XP · {enemy['gold']} monedas\n"
            f"   🎁 Botín posible: {loot_text}"
        )
    await _render_screen(
        message, "\n".join(lines),
        fight_keyboard(character_id, [entry[0] for entry in choices]),
        edit=edit,
    )


@router.message(Command("combatir", "explorar"))
async def combat_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    characters = db.list_characters(message.from_user.id)
    if not characters:
        await message.answer("Primero crea un personaje con /start.")
        return
    await _show_fight_menu(message, db, characters[0]["id"], message.from_user.id)


@router.callback_query(F.data.startswith("fight:list:"))
async def fight_list_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _show_fight_menu(callback.message, db, character_id, callback.from_user.id, edit=True)


def _has_active_enemy_objective(
    db: GameDatabase, character_id: int, enemy_id: str,
) -> bool:
    """Permite terminar objetivos ya aceptados aunque el personaje haya subido de nivel."""
    for quest_id, quest in QUESTS.items():
        if quest.get("type") != "hunt" or quest.get("enemy_id") != enemy_id:
            continue
        progress = db.get_quest(character_id, quest_id)
        if (
            progress
            and progress.get("status") == "active"
            and int(progress.get("progress", 0)) < int(quest["count"])
        ):
            return True

    day_key = datetime.now(timezone.utc).date().isoformat()
    daily = db.get_daily_quest(character_id, day_key)
    return bool(
        daily
        and daily.get("status") == "active"
        and daily.get("enemy_id") == enemy_id
        and int(daily.get("progress", 0)) < int(daily.get("target_count", 0))
    )


@router.callback_query(F.data.startswith("fight:start:"))
async def fight_start_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    enemy = ENEMIES.get(parts[3])
    if not character or not enemy:
        await callback.answer("Encuentro o personaje inválido.", show_alert=True)
        return
    current_enemy_ids = {
        available_id for available_id, _ in available_enemies(int(character["level"]))
    }
    objective_allows_enemy = _has_active_enemy_objective(
        db, character_id, parts[3]
    )
    if parts[3] not in current_enemy_ids and not objective_allows_enemy:
        await callback.answer(
            "Ese enemigo no pertenece a tu región o rango actual y no tienes un objetivo activo que lo requiera.",
            show_alert=True,
        )
        return
    if not db.start_battle(character_id, parts[3], enemy["hp"]):
        stats = db.get_character_stats(character_id)
        if stats and int(stats["hp"]) <= 0:
            regen_amount = health_regeneration_amount(int(stats["max_hp"]))
            await callback.answer(
                f"No tienes salud para combatir todavía. Recuperas +{regen_amount} "
                "salud por minuto completo fuera de combate; vuelve cuando recuperes "
                "al menos 1 punto.",
                show_alert=True,
            )
            return
        await callback.answer("Ya tienes un combate activo.", show_alert=True)
        if callback.message:
            await _show_fight_menu(callback.message, db, character_id, callback.from_user.id, edit=True)
        return
    rank = enemy.get("rank", "normal")
    opening = "⚠️ Un enemigo de élite te desafía." if rank == "elite" else "👑 ¡Un jefe custodia el camino!" if rank == "boss" else "¡El encuentro ha comenzado!"
    await callback.answer(opening)
    if callback.message:
        battle = db.get_battle(character_id)
        profile = player_profile(db, character)
        await _edit_screen(callback.message,
            f"⚔️ <b>¡{html.escape(enemy['name'])} te corta el paso!</b>\n"
            f"{html.escape(enemy['description'])}\n\n"
            f"Tu salud: {battle['player_hp']}/{profile['max_hp']} · "
            f"Salud enemiga: {battle['enemy_hp']}/{enemy['hp']}\n"
            f"Tu técnica: <b>{html.escape(profile['skill']['name'])}</b>.\n"
            + (f"⚠️ Este enemigo es de élite." if rank == "elite" else
               f"👑 Jefe: presta atención a sus ataques especiales y a su furia." if rank == "boss" else ""),
            reply_markup=battle_keyboard(character_id),
        )


async def _handle_battle_action(
    callback: CallbackQuery, db: GameDatabase, action: str, *, character_id: int
) -> None:
    # El ID llega separado de la acción: en los callbacks de habilidad,
    # el último segmento es el ID de la habilidad, no el del personaje.
    character = db.get_character(character_id, callback.from_user.id)
    battle = db.get_battle(character_id)
    if not character or not battle or battle["status"] != "active":
        await callback.answer("No tienes un combate activo.", show_alert=True)
        return
    enemy = ENEMIES.get(battle["enemy_id"])
    if not enemy:
        await callback.answer(
            "El enemigo ya no está disponible. Cierra el encuentro antiguo para continuar.",
            show_alert=True,
        )
        if callback.message:
            await _show_fight_menu(
                callback.message, db, character_id, callback.from_user.id, edit=True
            )
        return
    profile = player_profile(db, character)
    try:
        turn = resolve_turn(battle, enemy, profile, action)
    except ValueError as exc:
        await callback.answer(str(exc), show_alert=True)
        return
    xp_reward = gold_reward = 0
    drop = None
    quest_updates: list[tuple[str, int]] = []
    if turn["outcome"] == "won":
        xp_reward, gold_reward = scaled_rewards(character["level"], enemy)
        drop = roll_drop(enemy)
        for quest_id, quest in QUESTS.items():
            progress = db.get_quest(character_id, quest_id)
            if (quest.get("type") == "hunt" and quest.get("enemy_id") == battle["enemy_id"]
                    and progress and progress["status"] == "active"
                    and int(progress["progress"]) < int(quest["count"])):
                quest_updates.append((quest_id, int(quest["count"])))
    saved = db.resolve_battle_round(
        character_id, int(battle["round"]), turn["player_hp"], turn["enemy_hp"],
        turn["outcome"], xp_reward, gold_reward, drop, quest_updates,
        datetime.now(timezone.utc).date().isoformat() if turn["outcome"] == "won" else None,
    )
    if not saved:
        await callback.answer("Ese turno ya se procesó. Abre el combate para ver el estado actual.", show_alert=True)
        return
    await callback.answer("Turno resuelto.")
    if not callback.message:
        return
    if turn["outcome"] == "active":
        updated = db.get_battle(character_id)
        updated_character = db.get_character(character_id, callback.from_user.id)
        updated_profile = player_profile(db, updated_character)
        await _edit_screen(callback.message,
            turn["log"] + "\n\n"
            f"❤️ Tu salud: <b>{updated['player_hp']}/{updated_profile['max_hp']}</b>\n"
            f"❤️ Salud enemiga: <b>{updated['enemy_hp']}/{enemy['hp']}</b>\n"
            f"Ronda siguiente: {updated['round']}.",
            reply_markup=battle_keyboard(character_id),
        )
    elif turn["outcome"] == "won":
        updated_character = db.get_character(character_id, callback.from_user.id)
        level_text = (f"\n🎉 ¡Has subido al nivel {updated_character['level']}!"
                      if updated_character["level"] > character["level"] else "")
        loot_text = _new_gear_reward_text([drop]) if drop else ""
        quest_text = ""
        today_key = datetime.now(timezone.utc).date().isoformat()
        daily = db.get_daily_quest(character_id, today_key)
        if daily and daily["status"] == "active" and daily["enemy_id"] == battle["enemy_id"]:
            daily_state = f"{daily['progress']}/{daily['target_count']}"
            daily_text = " · contrato listo para reclamar" if daily["progress"] >= daily["target_count"] else ""
            quest_text += f"\n🌞 Encargo diario: {daily_state}{daily_text}"
        for quest_id, maximum in quest_updates:
            quest_progress = db.get_quest(character_id, quest_id)
            if quest_progress:
                current = int(quest_progress["progress"])
                status_text = " · objetivo completo; entrega en el tablón" if current >= maximum else ""
                quest_text += f"\n📜 {html.escape(QUESTS[quest_id]['title'])}: {current}/{maximum}{status_text}"
        await _edit_screen(callback.message,
            turn["log"] + "\n\n"
            f"🏆 <b>Victoria</b> · +{xp_reward} XP · +{gold_reward} monedas"
            f"{level_text}{loot_text}{quest_text}\n"
            f"Tu salud restante: {turn['player_hp']}/{profile['max_hp']}.",
            reply_markup=character_actions_keyboard(character_id),
        )
    else:
        regen_amount = health_regeneration_amount(int(profile["max_hp"]))
        await _edit_screen(callback.message,
            turn["log"] + "\n\n"
            "Te han llevado de vuelta al Refugio de los Caminos. Tu salud quedó en 0. "
            f"Recuperas +{regen_amount} de salud por cada minuto completo fuera de combate. "
            "No recibes recompensas por esta derrota.",
            reply_markup=character_actions_keyboard(character_id),
        )


@router.callback_query(F.data.startswith("battle:abilities:"))
async def battle_abilities_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    battle = db.get_battle(character_id)
    if not character or not battle or battle["status"] != "active":
        await callback.answer("No tienes un combate activo.", show_alert=True)
        return
    profile = player_profile(db, character)
    available = profile["abilities"]
    locked = profile["locked_abilities"]
    lines = ["📖 <b>Habilidades de clase</b>"]
    for ability in available:
        healing = max(0, int(ability.get("heal", 0)))
        healing_text = (
            f"\n   ❤️ Curación base: +{healing} de salud"
            if healing else ""
        )
        lines.append(
            f"\n✨ <b>{html.escape(ability['name'])}</b> · desbloqueada"
            f"\n   {html.escape(ability['description'])}"
            f"\n   Recarga: cada {ability['cooldown']} rondas"
            f"{healing_text}"
        )
    for ability in locked:
        lines.append(
            f"\n🔒 <b>{html.escape(ability['name'])}</b> · requiere nivel {ability['unlock_level']}"
        )
    await callback.answer()
    if callback.message:
        await _edit_screen(callback.message,
            "\n".join(lines),
            reply_markup=ability_keyboard(character_id, available),
        )


def _parse_battle_character_id(
    callback: CallbackQuery, expected_action: str, *, expected_segments: int = 3
) -> int | None:
    """Extrae el ID del personaje desde un callback de combate bien formado."""
    data = callback.data
    if not isinstance(data, str):
        return None
    parts = data.split(":")
    if (
        len(parts) != expected_segments
        or parts[0] != "battle"
        or parts[1] != expected_action
    ):
        return None
    try:
        return int(parts[2])
    except (TypeError, ValueError):
        return None


@router.callback_query(F.data.startswith("battle:ability:"))
async def battle_ability_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":") if isinstance(callback.data, str) else []
    character_id = _parse_battle_character_id(
        callback, "ability", expected_segments=4
    )
    if character_id is None or len(parts) != 4 or not parts[3]:
        await callback.answer("Habilidad inválida.", show_alert=True)
        return
    await _handle_battle_action(
        callback, db, parts[3], character_id=character_id
    )


@router.callback_query(F.data.startswith("battle:attack:"))
async def battle_attack_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    character_id = _parse_battle_character_id(callback, "attack")
    if character_id is None:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    await _handle_battle_action(
        callback, db, "attack", character_id=character_id
    )


@router.callback_query(F.data.startswith("battle:skill:"))
async def battle_skill_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    character_id = _parse_battle_character_id(callback, "skill")
    if character_id is None:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    await _handle_battle_action(
        callback, db, "skill", character_id=character_id
    )


@router.callback_query(F.data.startswith("battle:flee:"))
async def battle_flee_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    try:
        character_id = int(callback.data.rsplit(":", 1)[1])
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    battle = db.get_battle(character_id)
    if not battle or battle["status"] != "active":
        await callback.answer("No tienes un combate activo.", show_alert=True)
        return
    if not db.flee_battle(character_id, int(battle["round"])):
        await callback.answer("No se pudo abandonar el combate.", show_alert=True)
        return
    await callback.answer("Has escapado.")
    if callback.message:
        await _edit_screen(callback.message,
            "🏃 Has escapado del encuentro. Conservas la salud que te quedaba y no recibes recompensas.",
            reply_markup=character_actions_keyboard(character_id),
        )


# --- Árbol de talentos de combate ---
async def _show_talent_board(
    message: Message, db: GameDatabase, character_id: int, telegram_id: int, *,
    branch_id: str = "combat", edit: bool = False,
) -> None:
    character = db.get_character(character_id, telegram_id)
    if not character:
        await _render_screen(message, "No encontré ese personaje.", edit=edit)
        return
    if branch_id not in ("combat", "expedition"):
        branch_id = "combat"
    talents = get_class_talents(character["class_id"], branch_id)
    rows = db.get_character_talents(character_id, branch_id)
    ranks = {row["talent_id"]: int(row["rank"]) for row in rows}
    available_points = talent_points_for_level(character["level"])
    spent_points = sum(ranks.values())
    remaining_points = max(0, available_points - spent_points)
    spent_by_tier = {
        tier: sum(ranks.get(talent["id"], 0) for talent in talents if talent["tier"] == tier)
        for tier in (1, 2, 3)
    }
    branch_title = "combate" if branch_id == "combat" else "expedición"
    lines = [
        f"✨ <b>Talentos de {branch_title} · {html.escape(character['name'])}</b>",
        f"Clase: <b>{html.escape(character['class_id'].replace('_', ' ').title())}</b> · Nivel {character['level']}",
        f"Puntos de esta rama: <b>{spent_points}/{available_points}</b> invertidos · <b>{remaining_points}</b> disponibles",
        "Se obtiene 1 punto al nivel 10 y otro cada dos niveles.",
        ("Estas mejoras se aplican al combate normal." if branch_id == "combat"
         else "Estas mejoras afectan el daño, la supervivencia, la sanación y el botín de las expediciones."),
    ]
    actions: list[tuple[str, str]] = []
    for tier in (1, 2, 3):
        tier_level = 10 if tier == 1 else 20 if tier == 2 else 30
        required_prior = 0 if tier == 1 else 5 if tier == 2 else 10
        prior_spent = sum(spent_by_tier[previous] for previous in (1, 2, 3) if previous < tier)
        tier_status = "disponible" if character["level"] >= tier_level and prior_spent >= required_prior else "bloqueado"
        lines.append(
            f"\n<b>Rama {tier} · Nivel {tier_level}</b> — {tier_status} "
            f"({spent_by_tier[tier]} puntos invertidos)"
        )
        for talent in [entry for entry in talents if entry["tier"] == tier]:
            rank = ranks.get(talent["id"], 0)
            lines.append(
                f"\n✨ <b>{html.escape(talent['name'])}</b> · Rango {rank}/{talent['max_rank']}"
                f"\n   {html.escape(talent['description'])}"
                f"\n   Efecto por rango: {html.escape(describe_talent_effects(talent['effects']))}"
            )
            can_invest = (
                character["level"] >= talent["unlock_level"]
                and prior_spent >= talent["required_prior_points"]
                and remaining_points > 0
                and rank < talent["max_rank"]
            )
            if can_invest:
                actions.append((
                    f"➕ {talent['name'][:30]} · {rank}/{talent['max_rank']}",
                    f"talent:invest:{character_id}:{'c' if branch_id == 'combat' else 'e'}:{talent['id']}",
                ))
            elif rank >= talent["max_rank"]:
                lines.append("   <i>Rango máximo alcanzado.</i>")
            elif character["level"] < talent["unlock_level"]:
                lines.append(f"   <i>Se desbloquea en nivel {talent['unlock_level']}.</i>")
            elif prior_spent < talent["required_prior_points"]:
                lines.append(f"   <i>Invierte {talent['required_prior_points']} puntos en ramas anteriores.</i>")
            elif remaining_points <= 0:
                lines.append("   <i>No tienes puntos disponibles.</i>")
    lines.append(
        "<i>La asignación de puntos es permanente en esta versión de prueba; el sistema de reinicio se definirá junto con el balance.</i>"
    )
    await _render_screen(
        message,
        "\n".join(lines),
        talent_board_keyboard(character_id, actions, branch_id),
        edit=edit,
    )


@router.callback_query(F.data.startswith("talent:board:"))
async def talent_board_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) == 3:
        branch_id = "combat"
        raw_character_id = parts[2]
    elif len(parts) == 4 and parts[3] in ("c", "e"):
        branch_id = "combat" if parts[3] == "c" else "expedition"
        raw_character_id = parts[2]
    else:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(raw_character_id)
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await _show_talent_board(
            callback.message, db, character_id, callback.from_user.id,
            branch_id=branch_id, edit=True,
        )


@router.callback_query(F.data.startswith("talent:invest:"))
async def talent_invest_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    parts = callback.data.split(":")
    if len(parts) == 4:
        raw_character_id, talent_id, branch_id = parts[2], parts[3], "combat"
    elif len(parts) == 5 and parts[3] in ("c", "e"):
        raw_character_id, branch_code, talent_id = parts[2], parts[3], parts[4]
        branch_id = "combat" if branch_code == "c" else "expedition"
    else:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(raw_character_id)
    except (TypeError, ValueError):
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    if not db.get_character(character_id, callback.from_user.id):
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    if not db.invest_talent_point(character_id, talent_id, branch_id):
        await callback.answer(
            "No se pudo invertir el punto: revisa nivel, puntos disponibles y requisitos de la rama.",
            show_alert=True,
        )
        return
    await callback.answer("Punto de talento invertido.")
    if callback.message:
        await _show_talent_board(
            callback.message, db, character_id, callback.from_user.id,
            branch_id=branch_id, edit=True,
        )


# --- Comunidad, grupos, referidos y mercado ---

def _first_character_for_user(db: GameDatabase, telegram_id: int) -> dict | None:
    characters = db.list_characters(telegram_id)
    return characters[0] if characters else None


def _register_message_user(message: Message, db: GameDatabase) -> None:
    if message.from_user:
        db.upsert_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
        )


@router.message(Command("amigos"))
async def friends_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    friends = list_friends(db, message.from_user.id)
    requests = incoming_friend_requests(db, message.from_user.id)
    group_invites = incoming_group_invites(db, message.from_user.id)
    lines = ["👥 <b>Comunidad</b>"]
    lines.append("\n<b>Amigos</b>")
    lines.extend(
        f"• {html.escape(row.get('first_name') or row.get('username') or str(row['telegram_id']))}"
        f" · @{html.escape(row['username'])}" if row.get("username")
        else f"• {html.escape(row.get('first_name') or str(row['telegram_id']))}"
        for row in friends
    )
    if not friends:
        lines.append("Todavía no tienes amigos añadidos.")
    lines.append("\n<b>Solicitudes recibidas</b>")
    if requests:
        lines.extend(
            f"• {html.escape(row.get('first_name') or row.get('username') or str(row['telegram_id']))}"
            f" — acepta con <code>/aceptaramigo {row['telegram_id']}</code>"
            for row in requests
        )
    else:
        lines.append("No tienes solicitudes pendientes.")
    lines.append("\n<b>Invitaciones a grupo</b>")
    if group_invites:
        lines.extend(
            f"• Grupo #{row['group_id']} de {html.escape(row['leader_name'])}"
            f" — acepta con <code>/aceptargrupo {row['group_id']}</code>"
            for row in group_invites
        )
    else:
        lines.append("No tienes invitaciones pendientes.")
    lines.append("\nAñadir: <code>/amigo @usuario</code>")
    await message.answer("\n".join(lines))


@router.message(Command("amigo"))
async def add_friend_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("Uso: <code>/amigo @usuario</code>")
        return
    result = request_friend(db, message.from_user.id, parts[1])
    messages = {
        "sent": "Solicitud de amistad enviada.",
        "accepted": "La solicitud mutua se ha aceptado; ahora son amigos.",
        "already_friends": "Ya son amigos.",
        "already_pending": "Ya enviaste una solicitud a esa cuenta.",
        "not_found": "No encuentro esa cuenta. La persona debe haber iniciado el bot al menos una vez.",
        "self": "No puedes enviarte una solicitud a ti mismo.",
        "blocked": "No se puede enviar esa solicitud.",
    }
    await message.answer(messages.get(result, "No se pudo procesar la solicitud."))


@router.message(Command("aceptaramigo"))
async def accept_friend_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    parts = (message.text or "").split()
    try:
        requester_id = int(parts[1])
    except (IndexError, ValueError):
        await message.answer("Uso: <code>/aceptaramigo ID_TELEGRAM</code>. Consulta <code>/amigos</code>.")
        return
    if accept_friend(db, message.from_user.id, requester_id):
        await message.answer("🤝 Solicitud aceptada.")
    else:
        await message.answer("No existe una solicitud pendiente de esa cuenta.")


@router.message(Command("referido"))
async def referral_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2:
        result = register_referral(db, message.from_user.id, parts[1])
        messages = {
            "registered": "Código registrado. Cuando tu primer personaje alcance nivel 5, tú y quien te invitó recibirán 100 monedas una sola vez.",
            "self": "No puedes usar tu propio código.",
            "already_registered": "Tu cuenta ya tiene un referido asignado; no se puede cambiar.",
            "too_late": "El referido debe registrarse antes de que su personaje alcance el nivel 5.",
            "not_found": "Ese código no existe.",
            "user_missing": "Primero inicia el bot con /start.",
            "invalid": "Código inválido.",
        }
        await message.answer(messages.get(result, "No se pudo registrar el código."))
        return
    code = get_referral_code(db, message.from_user.id)
    if code:
        await message.answer(
            f"🎟️ <b>Tu código de referido:</b> <code>{code}</code>\n"
            "Compártelo con alguien que todavía no haya vinculado un referido. "
            "La recompensa se activa cuando esa cuenta alcanza el nivel 5."
        )


def _events_agenda_text(db: GameDatabase) -> str:
    events = list_community_events(db, 10)
    lines = ["🎉 <b>Eventos de la comunidad</b>"]
    if not events:
        lines.append("No hay eventos publicados por ahora.")
    for event in events:
        lines.append(
            f"\n<b>#{event['id']} · {html.escape(str(event['title']))}</b>"
            f"\n{html.escape(str(event['description']))}"
            f"\nInicio (UTC): {html.escape(str(event['starts_at']))}"
            f"\nNivel {event['min_level']}–{event['max_level']} · "
            f"{event['participant_count']}/{event['capacity']} plazas"
        )
    lines.append("\nInscríbete desde Comunidad → Eventos en el menú de tu personaje.")
    return "\n".join(lines)


@router.message(Command("evento"))
async def community_event_admin_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    raw = (message.text or "").partition(" ")[2].strip()
    if not raw:
        await message.answer(_events_agenda_text(db))
        return
    if not has_permission(db, message.from_user.id, "ranks"):
        await message.answer(
            "Crear o cerrar eventos está reservado a la administración. "
            "Usa /evento sin argumentos para ver la agenda."
        )
        return
    parts = [part.strip() for part in raw.split("|")]
    if len(parts) == 2 and parts[0].casefold() == "cerrar":
        try:
            event_id = int(parts[1])
        except ValueError:
            await message.answer("ID de evento inválido.")
            return
        closed = close_community_event(db, event_id, message.from_user.id)
        await message.answer("Inscripciones cerradas." if closed else "No existe un evento abierto creado por ti con ese ID.")
        return
    if len(parts) != 7 or parts[0].casefold() != "crear":
        await message.answer(
            "Formato de administración:\n"
            "<code>/evento crear | Título | Descripción | 2026-12-20T20:00:00-05:00 | nivel mínimo | nivel máximo | plazas</code>\n"
            "La fecha debe incluir zona horaria. Usa <code>/evento cerrar | ID</code> para cerrar inscripciones."
        )
        return
    _, title, description, starts_at, min_level, max_level, capacity = parts
    try:
        min_level, max_level, capacity = int(min_level), int(max_level), int(capacity)
    except ValueError:
        await message.answer("Los niveles y las plazas deben ser números enteros.")
        return
    db.upsert_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    event_id = create_community_event(
        db, message.from_user.id, title, description, starts_at,
        min_level, max_level, capacity,
    )
    if event_id is None:
        await message.answer("No se pudo crear. Revisa título (3–60), fecha con zona horaria, niveles (1–60) y plazas (1–500).")
        return
    await message.answer(
        f"🎉 Evento #{event_id} publicado.\n"
        f"<b>{html.escape(title)}</b>\n"
        "Los jugadores ya pueden verlo e inscribirse desde Comunidad → Eventos."
    )


async def _show_market(message: Message, db: GameDatabase, character: dict, *, edit: bool = False) -> None:
    listings = get_market_listings(db, 12)
    lines = [
        "🏪 <b>Mercado de jugadores</b>",
        f"Personaje: <b>{html.escape(character['name'])}</b> · Oro: <b>{character['gold']} 🪙</b>",
        "Precio total por el lote · comisión del vendedor: 5%.",
    ]
    rows = []
    if not listings:
        lines.append("\nNo hay ofertas activas. Publica la tuya con <code>/vender ID_OBJETO CANTIDAD PRECIO_TOTAL</code>.")
    for listing in listings:
        item = get_item(listing["item_id"]) or {"name": listing["item_id"]}
        own = int(listing["seller_character_id"]) == int(character["id"])
        lines.append(
            f"\n<b>#{listing['id']} · {html.escape(item['name'])}</b> ×{listing['quantity']}"
            f"\nVendedor: {html.escape(listing['seller_name'])} · {listing['price']} monedas"
            + (" · <b>tu oferta</b>" if own else "")
        )
        if own:
            rows.append([InlineKeyboardButton(
                text=f"Retirar mi oferta #{listing['id']}",
                callback_data=f"market:withdraw:{character['id']}:{listing['id']}",
            )])
        else:
            rows.append([InlineKeyboardButton(
                text=f"Comprar #{listing['id']} · {listing['price']} 🪙",
                callback_data=f"market:confirm:{character['id']}:{listing['id']}",
            )])
    rows.append([InlineKeyboardButton(
        text="🧙 Mercado NPC",
        callback_data=f"npc:menu:{character['id']}",
    )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al personaje", callback_data=f"char:{character['id']}"
    )])
    await _render_screen(message, "\n".join(lines),
                         InlineKeyboardMarkup(inline_keyboard=rows), edit=edit)


@router.message(Command("mercado"))
async def market_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start para usar el mercado.")
        return
    await _show_market(message, db, character)


@router.message(Command("vender"))
async def market_sell_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    parts = (message.text or "").split()
    if len(parts) != 4:
        items = db.get_items(character["id"])
        lines = ["Uso: <code>/vender ID_OBJETO CANTIDAD PRECIO_TOTAL</code>", "Objetos disponibles:"]
        for row in items:
            item = get_item(row["item_id"]) or {"name": row["item_id"]}
            lines.append(
                f"• <code>{row['item_id']}</code> — {html.escape(item['name'])} ×{row['quantity']}"
            )
        if not items:
            lines.append("Tu mochila está vacía.")
        await message.answer("\n".join(lines))
        return
    try:
        quantity, price = int(parts[2]), int(parts[3])
    except ValueError:
        await message.answer("Cantidad y precio deben ser números enteros.")
        return
    listing_id = create_market_listing(db, character["id"], parts[1], quantity, price)
    if listing_id is None:
        await message.answer("No se pudo publicar: comprueba el objeto, la cantidad y el precio.")
    else:
        await message.answer(
            f"📦 Oferta #{listing_id} publicada por {price} monedas. "
            "El objeto queda reservado durante 72 horas y vuelve a tu mochila si no se vende."
        )


@router.message(Command("retirarventa"))
async def market_cancel_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split()
    try:
        listing_id = int(parts[1])
    except (IndexError, ValueError):
        await message.answer("Uso: <code>/retirarventa ID_OFERTA</code>")
        return
    if not character:
        await message.answer("No tienes personajes.")
        return
    if cancel_market_listing(db, character["id"], listing_id):
        await message.answer("Oferta retirada. El objeto volvió a tu mochila.")
    else:
        await message.answer("No se pudo retirar: la oferta no existe o no te pertenece.")


NPC_SALE_ERRORS = {
    "invalid_item": "Ese objeto no existe.",
    "bound_item": "Ese objeto está ligado a su creador y no se puede vender.",
    "invalid_quantity": "Cantidad no válida.",
    "not_enough_items": "No tienes esa cantidad en la mochila.",
    "daily_limit": f"Ya vendiste el máximo de {NPC_DAILY_UNIT_LIMIT} objetos a los NPC hoy.",
    "order_unavailable": "Ese pedido ya no está disponible.",
    "order_remaining": "El pedido no admite más unidades; usa /vender_npc sin pedido.",
    "character_missing": "Ese personaje no existe.",
}


def _npc_menu(db: GameDatabase, character: dict) -> tuple[str, InlineKeyboardMarkup]:
    sales = npc_sales_today(db, character["id"])
    held = {row["item_id"]: int(row["quantity"]) for row in db.get_items(character["id"], "inventory")}
    lines = [
        "🧙 <b>Mercado NPC</b>",
        f"Personaje: <b>{html.escape(character['name'])}</b> · Oro: <b>{character['gold']} 🪙</b>",
        f"Ventas de hoy: <b>{sales['units']}/{NPC_DAILY_UNIT_LIMIT}</b> objetos · {sales['gold']} 🪙",
        "",
        "<b>Comerciantes</b> (compran cualquier objeto vendible)",
    ]
    for merchant in MARKET_NPC_MERCHANTS.values():
        lines.append(
            f"{merchant['icon']} <code>{merchant['id']}</code> · <b>{html.escape(merchant['name'])}</b> — "
            f"{html.escape(merchant['title'])} · base {int(round(merchant['rate'] * 100))}% "
            f"(+{int(round(merchant['bonus'] * 100))}% en {merchant['specialty']})"
        )
    lines.extend(["", "📢 <b>Pedidos del día</b>"])
    orders = get_npc_orders(db, 8)
    rows: list[list[InlineKeyboardButton]] = []
    if not orders:
        lines.append("Hoy no quedan pedidos activos.")
    for order in orders:
        have = held.get(order["item_id"], 0)
        qty = min(have, order["remaining"])
        lines.append(
            f"#{order['order_id']} {order['npc_icon']} {html.escape(order['npc_name'])} busca "
            f"<b>{html.escape(order['item_name'])}</b> ×{order['remaining']} · "
            f"<b>{order['unit_price']} 🪙</b> c/u"
        )
        if qty:
            rows.append([InlineKeyboardButton(
                text=f"💸 Vender {qty} × {order['item_name'][:22]} ({order['unit_price'] * qty} 🪙)",
                callback_data=f"npc:order:{character['id']}:{order['order_id']}:{qty}",
            )])
    rows.append([InlineKeyboardButton(
        text="↩️ Volver al mercado", callback_data=f"market:open:{character['id']}"
    )])
    lines.extend([
        "",
        "Venta directa: <code>/vender_npc ID_OBJETO CANTIDAD [COMERCIANTE]</code>",
    ])
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)


async def _show_npc_menu(
    message: Message, db: GameDatabase, character: dict, *, edit: bool = False
) -> None:
    text, markup = _npc_menu(db, character)
    await _render_screen(message, text, markup, edit=edit)


@router.message(Command("npc", "mercado_npc"))
async def npc_market_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start para usar el mercado NPC.")
        return
    await _show_npc_menu(message, db, character)


@router.message(Command("vender_npc"))
async def npc_sell_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    parts = (message.text or "").split()
    if len(parts) not in (3, 4):
        rows = []
        for row in db.get_items(character["id"], "inventory"):
            quote = npc_base_quote(row["item_id"])
            if quote:
                rows.append(
                    f"• <code>{row['item_id']}</code> — {html.escape(get_item(row['item_id'])['name'])} "
                    f"×{row['quantity']} · mejor: {quote['icon']} {html.escape(quote['npc_name'])} "
                    f"({quote['npc_id']}) a {quote['unit_price']} 🪙 c/u"
                )
        if not rows:
            rows.append("Tu mochila no tiene objetos vendibles.")
        await message.answer(
            "Uso: <code>/vender_npc ID_OBJETO CANTIDAD [COMERCIANTE]</code>\n"
            "Comerciantes: " + ", ".join(f"<code>{k}</code>" for k in MARKET_NPC_MERCHANTS) +
            "\n\n" + "\n".join(rows[:40])
        )
        return
    item_id, raw_qty = parts[1], parts[2]
    try:
        quantity = int(raw_qty)
    except ValueError:
        await message.answer("La cantidad debe ser un número entero.")
        return
    npc_id = parts[3] if len(parts) == 4 else None
    if not npc_id:
        quote = npc_base_quote(item_id)
        npc_id = quote["npc_id"] if quote else next(iter(MARKET_NPC_MERCHANTS))
    if npc_id not in MARKET_NPC_MERCHANTS:
        await message.answer("Comerciante desconocido. Usa: " + ", ".join(MARKET_NPC_MERCHANTS))
        return
    result = sell_to_npc(db, character["id"], item_id, quantity, npc_id)
    if isinstance(result, str):
        await message.answer(NPC_SALE_ERRORS.get(result, "No se pudo vender al NPC."))
        return
    item = get_item(result["item_id"]) or {"name": result["item_id"]}
    await message.answer(
        f"💸 Vendiste {result['quantity']} × {html.escape(item['name'])} a "
        f"<b>{html.escape(result['npc_name'])}</b> por <b>{result['total']} 🪙</b> "
        f"({result['unit_price']} c/u). Ventas de hoy: {result['sold_today']}/{result['daily_limit']}."
    )


@router.callback_query(F.data.startswith("npc:"))
async def npc_market_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    parts = (callback.data or "").split(":")
    try:
        if parts[1] == "menu" and len(parts) == 3:
            character_id = int(parts[2])
            character = db.get_character(character_id, callback.from_user.id)
            if not character:
                await callback.answer("Ese personaje no te pertenece.", show_alert=True)
                return
            await callback.answer()
            await _show_npc_menu(callback.message, db, character, edit=True)
            return
        if parts[1] == "order" and len(parts) == 5:
            character_id = int(parts[2])
            order_id = int(parts[3])
            requested = int(parts[4])
        else:
            raise ValueError
    except (ValueError, IndexError):
        await callback.answer("Acción de mercado NPC inválida.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    order = next((o for o in get_npc_orders(db, 20) if o["order_id"] == order_id), None)
    if not order:
        await callback.answer("Ese pedido ya no está disponible.", show_alert=True)
        await _show_npc_menu(callback.message, db, character, edit=True)
        return
    held = next((int(r["quantity"]) for r in db.get_items(character["id"], "inventory")
                 if r["item_id"] == order["item_id"]), 0)
    quantity = min(requested, held, order["remaining"])
    if quantity <= 0:
        await callback.answer("No tienes ese objeto.", show_alert=True)
        return
    result = sell_to_npc(
        db, character["id"], order["item_id"], quantity, order["npc_id"], order_id)
    if isinstance(result, str):
        await callback.answer(NPC_SALE_ERRORS.get(result, "No se pudo vender al NPC."), show_alert=True)
        return
    await callback.answer(f"Vendiste {result['quantity']} por {result['total']} 🪙.")
    fresh = db.get_character(character_id, callback.from_user.id) or character
    await _show_npc_menu(callback.message, db, fresh, edit=True)


@router.callback_query(F.data.startswith("market:"))
async def market_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    parts = (callback.data or "").split(":")
    if len(parts) == 3 and parts[1] == "open":
        try:
            character_id = int(parts[2])
        except ValueError:
            await callback.answer("Personaje inválido.", show_alert=True)
            return
        character = db.get_character(character_id, callback.from_user.id)
        if not character:
            await callback.answer("Ese personaje no te pertenece.", show_alert=True)
            return
        await callback.answer()
        await _show_market(callback.message, db, character, edit=True)
        return
    # Botones antiguos market:buy:<oferta>: van a confirmación, nunca compran.
    if len(parts) == 3 and parts[1] == "buy":
        character = _first_character_for_user(db, callback.from_user.id)
        if not character:
            await callback.answer("Primero crea un personaje.", show_alert=True)
            return
        parts = ["market", "confirm", str(character["id"]), parts[2]]
    if len(parts) != 4:
        await callback.answer("Acción de mercado inválida.", show_alert=True)
        return
    action = parts[1]
    try:
        character_id = int(parts[2])
        listing_id = int(parts[3])
    except ValueError:
        await callback.answer("Acción de mercado inválida.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    if action == "confirm":
        listing = next(
            (row for row in get_market_listings(db, 100) if int(row["id"]) == listing_id),
            None,
        )
        if not listing:
            await callback.answer("Esa oferta ya no está disponible.", show_alert=True)
            await _show_market(callback.message, db, character, edit=True)
            return
        if int(listing["seller_character_id"]) == character_id:
            await callback.answer("Es tu propia oferta; puedes retirarla.", show_alert=True)
            await _show_market(callback.message, db, character, edit=True)
            return
        item = get_item(listing["item_id"]) or {"name": listing["item_id"]}
        enough = int(character["gold"]) >= int(listing["price"])
        await callback.answer()
        await _edit_screen(
            callback.message,
            "🏪 <b>Confirmar compra</b>\n\n"
            f"<b>{html.escape(item['name'])}</b> ×{listing['quantity']} por "
            f"<b>{listing['price']} monedas</b>\n"
            f"Comprador: <b>{html.escape(character['name'])}</b> · "
            f"Oro: {character['gold']} → {int(character['gold']) - int(listing['price'])} 🪙"
            + ("" if enough else "\n\n⚠️ No tienes oro suficiente."),
            InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="✅ Confirmar compra",
                    callback_data=f"market:buy:{character_id}:{listing_id}",
                )],
                [InlineKeyboardButton(
                    text="✖️ Cancelar",
                    callback_data=f"market:open:{character_id}",
                )],
            ]),
        )
        return
    if action == "buy":
        result = buy_market_listing(db, character_id, listing_id)
        if not result:
            await callback.answer(
                "Compra no disponible: oferta vendida/caducada, saldo insuficiente o es tu propia oferta.",
                show_alert=True,
            )
            fresh = db.get_character(character_id, callback.from_user.id) or character
            await _show_market(callback.message, db, fresh, edit=True)
            return
        item = get_item(result["item_id"]) or {"name": result["item_id"]}
        await callback.answer("Compra completada.")
        await _edit_screen(
            callback.message,
            f"✅ Compraste {html.escape(item['name'])} ×{result['quantity']} por "
            f"{result['price']} monedas con {html.escape(character['name'])}. "
            f"Comisión del mercado: {result['fee']}.",
            InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🏪 Volver al mercado", callback_data=f"market:open:{character_id}")],
                [InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character_id}")],
            ]),
        )
        return
    if action == "withdraw":
        if cancel_market_listing(db, character_id, listing_id):
            await callback.answer("Oferta retirada; el objeto volvió a tu mochila.")
        else:
            await callback.answer("No se pudo retirar esa oferta.", show_alert=True)
        fresh = db.get_character(character_id, callback.from_user.id) or character
        await _show_market(callback.message, db, fresh, edit=True)
        return
    await callback.answer("Acción de mercado inválida.", show_alert=True)


from party_roles import ROLE_NAMES as ROLE_LABELS, role_for_class


async def _show_group(message: Message, db: GameDatabase, character: dict, telegram_id: int, *, edit: bool = False) -> None:
    group = get_group_for_character(db, character["id"])
    if not group:
        invites = incoming_group_invites(db, telegram_id)
        lines = [
            "👥 <b>Grupo</b>",
            f"Personaje: <b>{html.escape(character['name'])}</b>",
            "Todavía no perteneces a un grupo. Puedes crear uno e invitar a tus amigos (máximo cinco).",
        ]
        rows = [[InlineKeyboardButton(
            text="➕ Crear grupo", callback_data=f"group:create:{character['id']}"
        )]]
        for invite in invites[:10]:
            lines.append(f"📨 Invitación al grupo #{invite['group_id']}")
            rows.append([InlineKeyboardButton(
                text=f"✅ Aceptar invitación #{invite['group_id']}",
                callback_data=f"group:accept:{character['id']}:{invite['group_id']}",
            )])
        rows.append([InlineKeyboardButton(
            text="↩️ Volver al personaje", callback_data=f"char:{character['id']}"
        )])
        await _render_screen(message, "\n".join(lines),
                             InlineKeyboardMarkup(inline_keyboard=rows), edit=edit)
        return
    leader = next(
        (m for m in group["members"] if int(m["id"]) == int(group["leader_character_id"])),
        None,
    )
    lines = [
        f"👥 <b>Grupo #{group['id']}</b> · Líder: "
        f"{html.escape(leader['name']) if leader else '—'}",
        f"Personaje: <b>{html.escape(character['name'])}</b>",
    ]
    for member in group["members"]:
        class_info = get_class(member["class_id"]) or {}
        lines.append(
            f"• {html.escape(member['name'])} · Nv. {member['level']} · "
            f"{html.escape(class_info.get('name', member['class_id']))} · "
            f"{ROLE_LABELS.get(role_for_class(member['class_id']), 'DPS')}"
        )
    lines.append("Invita a un amigo con <code>/invitar @usuario</code> (solo el líder).")
    lines.append("El rol de mazmorra lo determina la clase: tanque, sanador, DPS o apoyo.")
    rows = [
        [InlineKeyboardButton(text="💬 Chat del grupo", callback_data=f"group:chatinfo:{character['id']}"),
         InlineKeyboardButton(text="📜 Historial", callback_data=f"group:history:{character['id']}")],
        [InlineKeyboardButton(text="🚪 Salir del grupo", callback_data=f"group:leaveconfirm:{character['id']}")],
        [InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character['id']}")],
    ]
    await _render_screen(message, "\n".join(lines),
                         InlineKeyboardMarkup(inline_keyboard=rows), edit=edit)


@router.message(Command("grupo"))
async def group_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    await _show_group(message, db, character, message.from_user.id)


@router.callback_query(F.data.startswith("group:"))
async def group_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    parts = (callback.data or "").split(":")
    if len(parts) < 3:
        await callback.answer("Acción de grupo inválida.", show_alert=True)
        return
    action = parts[1]
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    if action == "open":
        await callback.answer()
        await _show_group(callback.message, db, character, callback.from_user.id, edit=True)
    elif action == "create":
        if create_group(db, character_id):
            await callback.answer("Grupo creado.")
        else:
            await callback.answer(
                "No se pudo crear; quizá ya perteneces a un grupo.", show_alert=True
            )
        await _show_group(callback.message, db, character, callback.from_user.id, edit=True)
    elif action == "accept" and len(parts) == 4:
        try:
            group_id = int(parts[3])
        except ValueError:
            await callback.answer("Invitación inválida.", show_alert=True)
            return
        accepted = accept_group_invite(db, callback.from_user.id, character_id, group_id)
        await callback.answer(
            "Te uniste al grupo." if accepted else "Invitación inválida o grupo lleno.",
            show_alert=not accepted,
        )
        await _show_group(callback.message, db, character, callback.from_user.id, edit=True)
    elif action == "chatinfo":
        await callback.answer()
        await _edit_screen(
            callback.message,
            "💬 <b>Chat del grupo</b>\nEscribe <code>/chatgrupo tu mensaje</code> en este chat privado. "
            "Límite: cinco mensajes por minuto.",
            InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="↩️ Volver al grupo", callback_data=f"group:open:{character_id}")
            ]]),
        )
    elif action == "history":
        rows = recent_group_messages(db, character_id, 15)
        lines = ["👥 <b>Últimos mensajes del grupo</b>"]
        if rows:
            lines.extend(
                f"• <b>{html.escape(row['sender_name'])}:</b> {html.escape(row['message'])}"
                for row in rows
            )
        else:
            lines.append("No hay mensajes recientes.")
        await callback.answer()
        await _edit_screen(
            callback.message, "\n".join(lines),
            InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="↩️ Volver al grupo", callback_data=f"group:open:{character_id}")
            ]]),
        )
    elif action == "leaveconfirm":
        await callback.answer()
        await _edit_screen(
            callback.message,
            "🚪 <b>¿Salir del grupo?</b>\nSi eres el líder, el grupo se disolverá para todos.",
            InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Sí, salir", callback_data=f"group:leave:{character_id}")],
                [InlineKeyboardButton(text="✖️ Cancelar", callback_data=f"group:open:{character_id}")],
            ]),
        )
    elif action == "leave":
        left = leave_group(db, character_id)
        await callback.answer(
            "Has salido del grupo." if left else "No pertenecías a un grupo activo.",
            show_alert=not left,
        )
        await _show_group(callback.message, db, character, callback.from_user.id, edit=True)
    else:
        await callback.answer("Acción de grupo inválida.", show_alert=True)


@router.message(Command("invitar"))
async def group_invite_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split(maxsplit=1)
    if not character or len(parts) != 2:
        await message.answer("Uso: <code>/invitar @amigo</code>. Debes ser líder de un grupo.")
        return
    username = parts[1].strip().lstrip("@").casefold()
    friend = next(
        (row for row in list_friends(db, message.from_user.id)
         if str(row.get("username") or "").casefold() == username),
        None,
    )
    if not friend:
        await message.answer("Solo puedes invitar a alguien que ya esté en tu lista de amigos. Usa /amigos.")
        return
    result = invite_group_friend(db, character["id"], int(friend["telegram_id"]))
    messages = {
        "sent": "Invitación enviada.",
        "not_leader": "Solo el líder del grupo puede invitar.",
        "not_friend": "Esa cuenta no está en tu lista de amigos.",
        "full": "El grupo ya tiene cinco integrantes.",
        "already_invited": "Ya existe una invitación pendiente.",
        "user_missing": "La cuenta no está registrada.",
    }
    await message.answer(messages.get(result, "No se pudo enviar la invitación."))


@router.message(Command("aceptargrupo"))
async def group_accept_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split()
    try:
        group_id = int(parts[1])
    except (IndexError, ValueError):
        await message.answer("Uso: <code>/aceptargrupo ID_GRUPO</code>. Consulta /amigos.")
        return
    if not character:
        await message.answer("Primero crea un personaje.")
        return
    if accept_group_invite(db, message.from_user.id, character["id"], group_id):
        await message.answer(f"🤝 Te uniste al grupo #{group_id}.")
    else:
        await message.answer("Invitación inválida, caducada o el grupo está lleno.")


@router.message(Command("salirgrupo"))
async def group_leave_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    character = _first_character_for_user(db, message.from_user.id)
    if character and leave_group(db, character["id"]):
        await message.answer("Has salido del grupo. Si eras líder, el grupo se ha disuelto.")
    else:
        await message.answer("Tu personaje no pertenece a un grupo activo.")




@router.message(Command("rolgrupo"))
async def group_role_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("No tienes personajes.")
        return
    from party_roles import ROLE_NAMES, role_for_class
    role = role_for_class(character["class_id"])
    await message.answer(
        f"El rol de mazmorra de tu clase es <b>{html.escape(ROLE_NAMES[role])}</b>. "
        "No se puede cambiar manualmente: para cubrir Tanque o Sanador necesitas una clase de ese rol."
    )


@router.message(Command("chatgrupo"))
async def group_chat_command(message: Message, db: GameDatabase, bot: Bot) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    body = (message.text or "").partition(" ")[2].strip()
    if not character or not body:
        await message.answer("Uso: <code>/chatgrupo mensaje</code>. Debes pertenecer a un grupo.")
        return
    result = post_group_message(db, character["id"], message.from_user.id, body)
    if not result:
        await message.answer("No se pudo enviar: no perteneces a un grupo o el mensaje supera 400 caracteres.")
        return
    if result.get("error") == "rate_limited":
        await message.answer("Vas demasiado rápido. Límite: cinco mensajes por minuto.")
        return
    delivered = 0
    failed = 0
    text = (
        f"👥 <b>Grupo #{result['group_id']}</b>\n"
        f"<b>{html.escape(result['sender_name'])}:</b> {html.escape(result['message'])}"
    )
    for recipient_id in result["recipients"]:
        try:
            await bot.send_message(recipient_id, text, parse_mode="HTML")
            delivered += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            failed += 1
    await message.answer(
        f"Mensaje enviado a {delivered} compañero(s)."
        + (f" No se pudo entregar a {failed}; quizá no han iniciado el bot." if failed else "")
    )


@router.message(Command("historialgrupo"))
async def group_history_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("No tienes personajes.")
        return
    rows = recent_group_messages(db, character["id"], 15)
    if not rows:
        await message.answer("No hay mensajes recientes o no perteneces a un grupo.")
        return
    lines = ["👥 <b>Últimos mensajes del grupo</b>"]
    lines.extend(
        f"• <b>{html.escape(row['sender_name'])}:</b> {html.escape(row['message'])}"
        for row in rows
    )
    await message.answer("\n".join(lines))


@router.message(Command("creargremio"))
async def create_guild_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    name = (message.text or "").partition(" ")[2].strip()
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    if not name:
        await message.answer("Uso: <code>/creargremio Nombre del gremio</code>. El nombre debe tener entre 3 y 24 caracteres.")
        return
    if not can_use_reserved_name(db, message.from_user.id, name):
        await message.answer("⛔ " + RESERVED_NAME_MESSAGE)
        return
    guild_id = create_guild(db, character["id"], name)
    if guild_id is None:
        await message.answer("No se pudo crear: comprueba el nombre, que no exista ya y que tu personaje no pertenezca a otro gremio.")
        return
    await message.answer(f"🏰 Gremio <b>{html.escape(name.strip())}</b> creado. ID: <code>{guild_id}</code>. Invita amigos con /invitar_gremio @usuario.")


@router.message(Command("gremio"))
async def guild_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    guild = get_guild_for_character(db, character["id"])
    invites = incoming_guild_invites(db, message.from_user.id)
    lines = ["🏰 <b>Gremio</b>"]
    if guild:
        level = int(guild.get("level") or 1)
        xp = int(guild.get("xp") or 0)
        progress = guild_level_progress(level, xp)
        next_xp = progress.get("next_level_xp")
        lines.append(f"<b>{html.escape(guild['name'])}</b> · ID <code>{guild['id']}</code>")
        lines.append(
            f"Nivel <b>{level}</b> · XP {xp}" + (f"/{next_xp}" if next_xp else " (máx.)") +
            f" · Miembros: {len(guild['members'])}/{guild_member_limit(level)} · "
            f"Tu rango: {guild['member_role']}"
        )
        lines.append(f"Banco: <b>{int(guild.get('bank_gold') or 0)} 🪙</b> y {len(guild.get('bank_items') or [])} tipo(s) de objeto")
        if guild.get("notice"):
            lines.append(f"📌 Aviso: {html.escape(str(guild['notice']))}")
        for member in guild["members"]:
            lines.append(
                f"• {html.escape(member['name'])} · Nv. {member['level']} · "
                f"{html.escape(member['class_id'])} · {member['role']} · "
                f"{int(member.get('contribution_xp') or 0)} XP aportados"
            )
        lines.append("\nInvitar amigos: <code>/invitar_gremio @usuario</code>")
        lines.append("Chat: <code>/gchat mensaje</code> · Historial: <code>/historialgremio</code>")
        lines.append("Rangos: <code>/rango_gremio Nombre oficial|miembro</code> · Expulsar: <code>/expulsar_gremio Nombre</code>")
        lines.append("Banco: <code>/banco_gremio</code> · <code>/donar_gremio CANTIDAD</code> · <code>/donar_objeto ID CANTIDAD</code>")
        lines.append("Retirar (líder/oficial): <code>/retirar_gremio CANTIDAD</code> · <code>/retirar_objeto ID CANTIDAD</code>")
        lines.append("Aviso: <code>/aviso_gremio TEXTO</code>")
        lines.append("Eventos: <code>/eventos_gremio</code> · crear: <code>/evento_gremio Título | donacion 500 | 72 | Descripción</code>")
        lines.append("Apuntarse: <code>/apuntar_evento ID</code> · Cancelar: <code>/cancelar_evento ID</code>")
        lines.append("Ranking: <code>/ranking_gremios</code>")
        lines.append("Salir: <code>/salirgremio</code>")
    else:
        lines.append("No perteneces a ningún gremio.")
        lines.append("Crear uno: <code>/creargremio Nombre</code>")
    if invites:
        lines.append("\n<b>Invitaciones recibidas</b>")
        lines.extend(
            f"• {html.escape(row['guild_name'])} de {html.escape(row['inviter_name'])} "
            f"— <code>/aceptargremio {row['guild_id']}</code>"
            for row in invites
        )
    await message.answer("\n".join(lines))


@router.message(Command("invitar_gremio"))
async def guild_invite_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split(maxsplit=1)
    if not character or len(parts) != 2:
        await message.answer("Uso: <code>/invitar_gremio @amigo</code>. Debes ser líder u oficial.")
        return
    username = parts[1].strip().lstrip("@").casefold()
    friend = next(
        (row for row in list_friends(db, message.from_user.id)
         if str(row.get("username") or "").casefold() == username),
        None,
    )
    if not friend:
        await message.answer("Solo puedes invitar a una persona de tu lista de amigos. Usa /amigos.")
        return
    result = invite_guild_friend(db, character["id"], int(friend["telegram_id"]))
    messages = {
        "sent": "Invitación al gremio enviada.",
        "not_officer": "Solo el líder o un oficial puede invitar.",
        "not_friend": "Primero deben ser amigos.",
        "user_missing": "La cuenta no está registrada en el bot.",
        "already_in_guild": "Esa persona ya pertenece a un gremio.",
        "full": "El gremio alcanzó su límite de miembros.",
        "already_invited": "Ya tiene una invitación pendiente.",
    }
    await message.answer(messages.get(result, "No se pudo enviar la invitación."))


@router.message(Command("aceptargremio"))
async def guild_accept_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split()
    try:
        guild_id = int(parts[1])
    except (IndexError, ValueError):
        await message.answer("Uso: <code>/aceptargremio ID_GREMIO</code>. Consulta /gremio.")
        return
    if not character:
        await message.answer("Primero crea un personaje.")
        return
    if accept_guild_invite(db, message.from_user.id, character["id"], guild_id):
        await message.answer(f"🤝 Te uniste al gremio #{guild_id}.")
    else:
        await message.answer("Invitación inválida, caducada o el gremio está lleno; comprueba que tu personaje no esté en otro gremio.")



@router.message(Command("rango_gremio"))
async def guild_role_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    raw = (message.text or "").partition(" ")[2].strip()
    try:
        target_name, role = raw.rsplit(maxsplit=1)
    except ValueError:
        await message.answer("Uso: <code>/rango_gremio NombrePersonaje oficial|miembro</code>")
        return
    if not character:
        await message.answer("No tienes personajes.")
        return
    guild = get_guild_for_character(db, character["id"])
    target = next(
        (row for row in guild["members"] if row["name"].casefold() == target_name.casefold()),
        None,
    ) if guild else None
    if not target:
        await message.answer("No encuentro ese personaje en tu gremio.")
        return
    normalized_role = {"oficial": "officer", "miembro": "member"}.get(role.casefold())
    result = set_guild_member_role(db, character["id"], target["id"], normalized_role or "")
    messages = {
        "updated": f"Rango actualizado para {html.escape(target['name'])}.",
        "not_leader": "Solo el líder puede cambiar rangos.",
        "self": "No puedes cambiar tu propio rango.",
        "leader": "No se puede cambiar el rango del líder.",
        "invalid_role": "Rango inválido. Usa oficial o miembro.",
    }
    await message.answer(messages.get(result, "No se pudo cambiar el rango."))


@router.message(Command("expulsar_gremio"))
async def guild_kick_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    target_name = (message.text or "").partition(" ")[2].strip()
    if not character or not target_name:
        await message.answer("Uso: <code>/expulsar_gremio NombrePersonaje</code>")
        return
    guild = get_guild_for_character(db, character["id"])
    target = next(
        (row for row in guild["members"] if row["name"].casefold() == target_name.casefold()),
        None,
    ) if guild else None
    if not target:
        await message.answer("No encuentro ese personaje en tu gremio.")
        return
    result = kick_guild_member(db, character["id"], target["id"])
    messages = {
        "removed": f"{html.escape(target['name'])} ha salido del gremio.",
        "no_permission": "No tienes permiso para expulsar a ese miembro.",
        "self": "Usa /salirgremio para salir tú.",
        "leader": "No se puede expulsar al líder.",
        "not_same_guild": "Ese personaje no pertenece a tu gremio.",
    }
    await message.answer(messages.get(result, "No se pudo expulsar al miembro."))


@router.message(Command("salirgremio"))
async def guild_leave_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("No tienes personajes.")
        return
    result = leave_guild(db, character["id"])
    messages = {
        "left": "Has salido del gremio.",
        "leadership_transferred": "Has salido y el liderazgo pasó al miembro con más antigüedad.",
        "disbanded": "Eras el último miembro; el gremio se ha cerrado.",
        "not_member": "No perteneces a un gremio.",
    }
    await message.answer(messages.get(result, "No se pudo salir del gremio."))


@router.message(Command("gchat"))
async def guild_chat_command(message: Message, db: GameDatabase, bot: Bot) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    body = (message.text or "").partition(" ")[2].strip()
    if not character:
        await message.answer("No tienes personajes.")
        return
    if not body:
        await message.answer("Uso: <code>/gchat Tu mensaje</code> (máximo 400 caracteres).")
        return
    result = post_guild_message(db, character["id"], message.from_user.id, body)
    if not result:
        await message.answer("No se pudo enviar: no perteneces a un gremio o el mensaje supera 400 caracteres.")
        return
    if result.get("error") == "rate_limited":
        await message.answer("Vas demasiado rápido. Límite: cinco mensajes por minuto.")
        return
    delivered = 0
    failed = 0
    text = (
        f"🏰 <b>{html.escape(result['guild_name'])}</b>\n"
        f"<b>{html.escape(result['sender_name'])}:</b> {html.escape(result['message'])}"
    )
    for recipient_id in result["recipients"]:
        try:
            await bot.send_message(recipient_id, text, parse_mode="HTML")
            delivered += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            failed += 1
    await message.answer(f"Mensaje enviado a {delivered} miembro(s)." + (f" No se pudo entregar a {failed}; quizá no han iniciado el bot." if failed else ""))


@router.message(Command("historialgremio"))
async def guild_history_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("No tienes personajes.")
        return
    rows = recent_guild_messages(db, character["id"], 15)
    if not rows:
        await message.answer("No hay mensajes recientes o no perteneces a un gremio.")
        return
    lines = ["🏰 <b>Últimos mensajes del gremio</b>"]
    lines.extend(
        f"• <b>{html.escape(row['sender_name'])}:</b> {html.escape(row['message'])}"
        for row in rows
    )
    await message.answer("\n".join(lines))


# --- Gremios: banco, contribuciones y eventos de gremio ---------------------

GUILD_BANK_ERRORS = {
    "not_member": "No perteneces a ningún gremio activo.",
    "no_permission": "Solo el líder y los oficiales pueden retirar del banco.",
    "invalid_amount": "Cantidad no válida: el oro a donar debe ser mínimo 10.",
    "insufficient_gold": "No tienes oro suficiente.",
    "insufficient_bank": "El banco del gremio no tiene tantas unidades.",
    "unknown_item": "Ese objeto no existe.",
    "bound_item": "Ese objeto está ligado a su creador y no puede donarse.",
    "not_enough_items": "No tienes esa cantidad en la mochila.",
    "invalid_quantity": "Cantidad no válida.",
}

GUILD_EVENT_ERRORS = {
    "not_member": "No perteneces a ningún gremio activo.",
    "no_permission": "Solo el líder y los oficiales pueden gestionar eventos.",
    "invalid_title": "El título debe tener entre 3 y 60 caracteres.",
    "invalid_goal_type": "Tipo de objetivo no válido: usa donacion o mazmorra.",
    "invalid_goal": "Objetivo fuera de rango: donación 100-1.000.000 de oro o 1-50 mazmorras.",
    "invalid_duration": "La duración debe estar entre 1 y 168 horas.",
    "too_many_active": "Ya hay 3 eventos activos en el gremio.",
    "not_available": "Ese evento no está disponible.",
    "expired": "Ese evento ya terminó.",
    "already_joined": "Ya estás apuntado a ese evento.",
}


def _guild_event_feedback(result: dict) -> str:
    lines = []
    guild = result.get("guild") or {}
    if guild.get("level_up"):
        lines.append(f"🏆 ¡El gremio subió al nivel {guild.get('level')}!")
    for item in result.get("completed_events") or []:
        text = (
            f"🎉 Evento completado: «{html.escape(str(item['title']))}» · "
            f"+{item['reward_gold_each']} oro a {item['participants']} participante(s) · "
            f"+{item['reward_guild_xp']} XP de gremio"
        )
        if item.get("guild_level_up"):
            text += f" · ¡gremio al nivel {item['guild_level']}!"
        lines.append(text)
    return ("\n" + "\n".join(lines)) if lines else ""


def _guild_bank_text(db: GameDatabase, character_id: int, notice: str = "") -> str:
    guild = get_guild_for_character(db, character_id)
    if not guild:
        return "🏦 <b>Banco del gremio</b>\nNo perteneces a ningún gremio activo."
    bank = get_guild_bank(db, int(guild["id"]))
    lines = [
        "🏦 <b>Banco del gremio</b>",
        f"<b>{html.escape(str(guild['name']))}</b> · Oro: <b>{bank['gold']} 🪙</b>",
        "",
        "📦 <b>Objetos guardados</b>",
    ]
    if bank["items"]:
        for row in bank["items"]:
            item = get_item(row["item_id"]) or {"name": row["item_id"]}
            lines.append(f"• <code>{row['item_id']}</code> — {html.escape(item['name'])} ×{row['quantity']}")
    else:
        lines.append("El banco de objetos está vacío.")
    lines.append("")
    lines.append("📜 <b>Últimos movimientos</b>")
    actions = {"deposit": "donó", "withdraw": "retiró"}
    if bank["log"]:
        for row in bank["log"][:10]:
            detail = (f"🪙 {row['amount']}" if row["kind"] == "gold"
                      else f"📦 {html.escape(str(row.get('item_id') or 'objeto'))} ×{row['amount']}")
            lines.append(
                f"• {html.escape(str(row['character_name']))} {actions.get(row['action'], row['action'])} {detail}"
            )
    else:
        lines.append("Sin movimientos todavía.")
    lines.append("")
    lines.append("Donar oro: <code>/donar_gremio CANTIDAD</code> (mín. 10; 10 de oro = 1 XP de gremio)")
    lines.append("Donar objeto: <code>/donar_objeto ID_OBJETO CANTIDAD</code>")
    lines.append("Retirar (líder/oficial): <code>/retirar_gremio CANTIDAD</code> · <code>/retirar_objeto ID CANTIDAD</code>")
    return "\n".join(lines)


def _guild_events_text(db: GameDatabase, character_id: int, notice: str = "") -> str:
    guild = get_guild_for_character(db, character_id)
    if not guild:
        return "⚔️ <b>Eventos de gremio</b>\nNo perteneces a ningún gremio activo."
    events = list_guild_events(db, int(guild["id"]), character_id, 12)
    lines = ["⚔️ <b>Eventos de gremio</b>", f"<b>{html.escape(str(guild['name']))}</b>"]
    if notice:
        lines.extend(["", notice])
    goal_names = {"donation": "Donar oro al banco", "dungeon": "Completar mazmorras en grupo"}
    if not events:
        lines.extend(["", "No hay eventos publicados todavía."])
    for event in events:
        icon = "⚔️" if event["status"] == "active" else ("🏆" if event["status"] == "completed" else "✖️")
        lines.append(
            f"\n{icon} <b>#{event['id']} · {html.escape(str(event['title']))}</b> · {event['status']}"
        )
        if event.get("description"):
            lines.append(html.escape(str(event["description"])))
        lines.append(
            f"{goal_names.get(event['goal_type'], event['goal_type'])}: "
            f"<b>{event['goal_progress']}/{event['goal_target']}</b> · "
            f"{event['participant_count']} apuntado(s) · termina {html.escape(str(event['ends_at']))} UTC"
        )
        lines.append(
            f"🎁 Recompensa por participante: {event['reward_gold']} 🪙 · +{event['reward_guild_xp']} XP de gremio"
            + (f" · repartida a {event['rewarded_count']}" if event["status"] == "completed" else "")
        )
        if event["status"] == "active":
            lines.append("✅ Apuntado" if event["joined"] else f"Apúntate con /apuntar_evento {event['id']}")
    lines.append("\nCrear evento (líder/oficial):")
    lines.append("<code>/evento_gremio Título | donacion 500 | 72 | Descripción</code>")
    lines.append("<code>/evento_gremio Título | mazmorra 5 | 48 | Descripción</code>")
    lines.append("Máximo 3 eventos activos. Cancelar: <code>/cancelar_evento ID</code>")
    return "\n".join(lines)


@router.message(Command("banco_gremio"))
async def guild_bank_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    await message.answer(_guild_bank_text(db, character["id"]))


@router.message(Command("donar_gremio"))
async def guild_donate_gold_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    raw = (message.text or "").partition(" ")[2].strip()
    try:
        amount = int(raw)
    except ValueError:
        await message.answer("Uso: <code>/donar_gremio CANTIDAD</code> (mínimo 10 de oro).")
        return
    result = guild_contribute_gold(db, character["id"], amount)
    if isinstance(result, str):
        await message.answer(GUILD_BANK_ERRORS.get(result, "No se pudo donar el oro."))
        return
    bank = get_guild_bank(db, result["guild_id"])
    await message.answer(
        f"💰 Donaste <b>{result['amount']} 🪙</b> al banco del gremio "
        f"(+{result['xp_gained']} XP de gremio). Banco: <b>{bank['gold']} 🪙</b>."
        + _guild_event_feedback(result)
    )


@router.message(Command("donar_objeto"))
async def guild_donate_item_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split()
    if not character or len(parts) != 3:
        await message.answer("Uso: <code>/donar_objeto ID_OBJETO CANTIDAD</code>. Consulta tu mochila con /mochila.")
        return
    try:
        quantity = int(parts[2])
    except ValueError:
        await message.answer("La cantidad debe ser un número entero.")
        return
    result = guild_contribute_item(db, character["id"], parts[1], quantity)
    if isinstance(result, str):
        await message.answer(GUILD_BANK_ERRORS.get(result, "No se pudo donar el objeto."))
        return
    await message.answer(
        f"📦 Donaste <b>{result['quantity']} × {html.escape(result['item_name'])}</b> "
        f"al banco del gremio (+{result['xp_gained']} XP de gremio)."
        + _guild_event_feedback(result)
    )


@router.message(Command("retirar_gremio"))
async def guild_withdraw_gold_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    raw = (message.text or "").partition(" ")[2].strip()
    try:
        amount = int(raw)
    except ValueError:
        await message.answer("Uso: <code>/retirar_gremio CANTIDAD</code> (solo líder u oficial).")
        return
    result = guild_withdraw_gold(db, character["id"], amount)
    if isinstance(result, str):
        await message.answer(GUILD_BANK_ERRORS.get(result, "No se pudo retirar el oro."))
        return
    await message.answer(f"🏦 Retiraste <b>{result['amount']} 🪙</b> del banco del gremio.")


@router.message(Command("retirar_objeto"))
async def guild_withdraw_item_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    parts = (message.text or "").split()
    if not character or len(parts) != 3:
        await message.answer("Uso: <code>/retirar_objeto ID_OBJETO CANTIDAD</code> (solo líder u oficial).")
        return
    try:
        quantity = int(parts[2])
    except ValueError:
        await message.answer("La cantidad debe ser un número entero.")
        return
    result = guild_withdraw_item(db, character["id"], parts[1], quantity)
    if isinstance(result, str):
        await message.answer(GUILD_BANK_ERRORS.get(result, "No se pudo retirar el objeto."))
        return
    await message.answer(
        f"📦 Retiraste <b>{result['quantity']} × {html.escape(result['item_name'])}</b> del banco del gremio."
    )


@router.message(Command("aviso_gremio"))
async def guild_notice_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    raw_notice = (message.text or "").partition(" ")[2].strip()
    if not character or not raw_notice:
        await message.answer("Uso: <code>/aviso_gremio TEXTO</code> (máx. 200 caracteres; líder u oficial).")
        return
    result = set_guild_notice(db, character["id"], raw_notice)
    if result != "updated":
        await message.answer(GUILD_BANK_ERRORS.get(result, "No se pudo guardar el aviso."))
        return
    await message.answer("📌 Aviso del gremio actualizado.")


@router.message(Command("evento_gremio", "crear_evento_gremio"))
async def guild_event_create_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    raw = (message.text or "").partition(" ")[2].strip()
    if not character or not raw:
        await message.answer(
            "Uso: <code>/evento_gremio Título | donacion 500 | 72 | Descripción</code>\n"
            "O bien: <code>/evento_gremio Título | mazmorra 5 | 48 | Descripción</code>"
        )
        return
    chunks = [chunk.strip() for chunk in raw.split("|")]
    if len(chunks) < 2:
        await message.answer("Falta el objetivo. Usa <code>Título | donacion 500 | 72 | Descripción</code>.")
        return
    title = chunks[0]
    goal_parts = chunks[1].split()
    type_labels = {"donacion": "donation", "donación": "donation", "donation": "donation",
                   "mazmorra": "dungeon", "mazmorras": "dungeon", "dungeon": "dungeon"}
    try:
        goal_type = type_labels.get(goal_parts[0].casefold(), "")
        goal_target = int(goal_parts[1])
    except (IndexError, ValueError):
        await message.answer("Objetivo inválido. Ejemplo: <code>donacion 500</code> o <code>mazmorra 5</code>.")
        return
    try:
        duration = int(chunks[2]) if len(chunks) > 2 and chunks[2] else 72
    except ValueError:
        await message.answer("La duración debe ser un número de horas (1-168).")
        return
    description = chunks[3] if len(chunks) > 3 else ""
    result = create_guild_event(
        db, character["id"], title, description, goal_type, goal_target, duration
    )
    if isinstance(result, str):
        await message.answer(GUILD_EVENT_ERRORS.get(result, "No se pudo crear el evento."))
        return
    await message.answer(
        f"⚔️ Evento de gremio <b>#{result}</b> publicado. Los miembros pueden apuntarse con /apuntar_evento {result}"
    )


@router.message(Command("eventos_gremio"))
async def guild_events_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    await message.answer(_guild_events_text(db, character["id"]))


@router.message(Command("apuntar_evento"))
async def guild_event_join_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    raw = (message.text or "").partition(" ")[2].strip().lstrip("#")
    try:
        event_id = int(raw)
    except ValueError:
        await message.answer("Uso: <code>/apuntar_evento ID</code>. Consulta /eventos_gremio.")
        return
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    result = join_guild_event(db, character["id"], event_id)
    await message.answer(
        "✅ Te apuntaste al evento. Participa antes de que termine para recibir la recompensa."
        if result == "joined" else GUILD_EVENT_ERRORS.get(result, "No se pudo completar la inscripción.")
    )


@router.message(Command("cancelar_evento"))
async def guild_event_cancel_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    character = _first_character_for_user(db, message.from_user.id)
    raw = (message.text or "").partition(" ")[2].strip().lstrip("#")
    try:
        event_id = int(raw)
    except ValueError:
        await message.answer("Uso: <code>/cancelar_evento ID</code> (líder u oficial).")
        return
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    result = cancel_guild_event(db, character["id"], event_id)
    await message.answer(
        "✖️ Evento cancelado." if result == "cancelled"
        else GUILD_EVENT_ERRORS.get(result, "No se pudo cancelar el evento.")
    )


@router.message(Command("ranking_gremios"))
async def guild_ranking_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user or message.chat.type != "private":
        return
    from community_systems import guild_leaderboard

    rows = guild_leaderboard(db, 10)
    lines = ["🏆 <b>Ranking de gremios</b>"]
    if not rows:
        lines.append("Todavía no hay gremios activos.")
    for row in rows:
        lines.append(
            f"#{row['rank']} <b>{html.escape(str(row['name']))}</b> · Nv. {row['level']} · "
            f"{row['xp']} XP · {row['member_count']}/{row['member_limit']} miembros · "
            f"Banco {row['bank_gold']} 🪙"
        )
    await message.answer("\n".join(lines))



# --- Navegación de Comunidad y Gremios con botones inline ---

def _guild_screen_text(
    guild: dict | None, invites: list[dict], notice: str | None = None
) -> str:
    lines = []
    if notice:
        lines.extend([notice, ""])
    lines.append("🏰 <b>Gremios</b>")
    if not guild:
        lines.append("Todavía no perteneces a ningún gremio.")
        lines.append("Puedes crear uno o aceptar una invitación recibida.")
    else:
        level = int(guild.get("level") or 1)
        xp = int(guild.get("xp") or 0)
        progress = guild_level_progress(level, xp)
        next_xp = progress.get("next_level_xp")
        lines.append(f"<b>{html.escape(str(guild['name']))}</b> · Nivel <b>{level}</b>")
        lines.append(
            f"XP de gremio: <b>{xp}</b>"
            + (f"/{next_xp} ({progress['progress_percent']}%)" if next_xp else " · nivel máximo")
            + f" · +{int(round((1 + 0.05 * min(level - 1, 10) - 1) * 100))}% oro en eventos"
        )
        lines.append(
            f"Miembros: <b>{len(guild['members'])}/{guild_member_limit(level)}</b> · "
            f"Tu rango: <b>{_guild_role_label(guild.get('member_role'))}</b>"
        )
        lines.append(f"Banco: <b>{int(guild.get('bank_gold') or 0)} 🪙</b> y {len(guild.get('bank_items') or [])} tipo(s) de objeto")
        if guild.get("notice"):
            lines.append(f"📌 Aviso: {html.escape(str(guild['notice']))}")
        lines.append("")
        role_labels = {"leader": "Líder", "officer": "Oficial", "member": "Miembro"}
        for member in guild["members"]:
            lines.append(
                f"• {html.escape(str(member['name']))} · Nv. {int(member['level'])} · "
                f"{role_labels.get(str(member['role']), 'Miembro')} · "
                f"{int(member.get('contribution_xp') or 0)} XP aportados"
            )
    if invites and not guild:
        lines.extend(["", f"📨 Invitaciones pendientes: <b>{len(invites)}</b>"])
    return "\n".join(lines)


def _guild_directory_text(
    guilds: list[dict],
    page: int = 0,
    notice: str | None = None,
    query: str | None = None,
    more_results: bool = False,
) -> str:
    lines = []
    if notice:
        lines.extend([notice, ""])
    lines.append("🔎 <b>Buscar gremio</b>")
    if query:
        lines.append(f"Resultados para: <b>{html.escape(query)}</b>")
    if guilds:
        lines.append("")
        for guild in guilds:
            name = html.escape(str(guild.get("name") or "Gremio"))
            members = int(guild.get("member_count") or 0)
            limit = int(guild.get("member_limit") or 30)
            lines.append(
                f"• <b>{name}</b> · Nv. {int(guild.get('level') or 1)} · {members}/{limit} miembros"
            )
    else:
        lines.append("\nNo hay gremios disponibles que coincidan con la búsqueda.")
    if more_results:
        lines.extend(["", "Hay más coincidencias. Prueba con una búsqueda más específica."])
    elif not query:
        lines.extend(["", f"Página {int(page) + 1}. Selecciona un gremio para unirte."])
    return "\n".join(lines)


def _guild_role_label(role: str | None) -> str:
    return {"leader": "Líder", "officer": "Oficial", "member": "Miembro"}.get(
        str(role), "Miembro"
    )


def _guild_input_marker(action: str, character_id: int, parent_message_id: int) -> str:
    payload = f"{action}:{int(character_id)}:{int(parent_message_id)}".encode("ascii")
    invisible_bits = "".join(
        "\u200b" if ((byte >> shift) & 1) == 0 else "\u200c"
        for byte in payload
        for shift in range(7, -1, -1)
    )
    return "\u2063" + invisible_bits


def _decode_guild_input_marker(text: str) -> tuple[str, int, int] | None:
    match = re.search(r"\u2063([\u200b\u200c]+)", str(text or ""))
    if not match:
        return None
    bits = match.group(1)
    if len(bits) % 8:
        return None
    raw = bytearray()
    for start in range(0, len(bits), 8):
        value = 0
        for char in bits[start:start + 8]:
            value = (value << 1) | (1 if char == "\u200c" else 0)
        raw.append(value)
    try:
        action, raw_character_id, raw_parent_message_id = raw.decode("ascii").split(":")
        if action not in ("create", "chat", "search"):
            return None
        return action, int(raw_character_id), int(raw_parent_message_id)
    except (UnicodeDecodeError, ValueError):
        return None


async def _begin_guild_text_input(
    callback: CallbackQuery, db: GameDatabase, action: str, character_id: int
) -> None:
    if not callback.message:
        return
    if action == "create":
        screen_text = (
            "🏰 <b>Crear gremio</b>\n"
            "Responde al mensaje que aparecerá con un nombre de entre 3 y 24 caracteres."
        )
        prompt = (
            "Escribe el nombre de tu nuevo gremio (3–24 caracteres).\n"
            + _guild_input_marker(action, character_id, callback.message.message_id)
        )
        placeholder = "Nombre del gremio"
    elif action == "chat":
        screen_text = (
            "💬 <b>Chat del gremio</b>\n"
            "Responde al mensaje que aparecerá para enviar un mensaje de hasta 400 caracteres."
        )
        prompt = (
            "Escribe el mensaje para los miembros de tu gremio (máximo 400 caracteres).\n"
            + _guild_input_marker(action, character_id, callback.message.message_id)
        )
        placeholder = "Mensaje para el gremio"
    else:
        screen_text = (
            "🔎 <b>Buscar gremio</b>\n"
            "Escribe el nombre o una parte del nombre del gremio que quieres encontrar."
        )
        prompt = (
            "Escribe el nombre o parte del nombre del gremio.\n"
            + _guild_input_marker(action, character_id, callback.message.message_id)
        )
        placeholder = "Nombre del gremio"
    await _edit_screen(callback.message, screen_text)
    sent_prompt = await callback.message.answer(
        prompt,
        reply_markup=ForceReply(
            selective=True,
            input_field_placeholder=placeholder,
        ),
    )
    set_guild_text_input(
        db, callback.from_user.id, action, character_id,
        callback.message.message_id, sent_prompt.message_id,
    )


async def _handle_guild_text_input(message: Message, db: GameDatabase) -> bool:
    if (
        not message.from_user
        or getattr(message.chat, "type", "private") != "private"
        or not message.text
        or not callable(getattr(db, "connection", None))
    ):
        return False
    community_pending = get_community_text_input(db, message.from_user.id)
    if community_pending:
        character_id = int(community_pending["character_id"])
        action = str(community_pending["action"])
        clear_community_text_input(db, message.from_user.id)
        await _remove_name_input(message)
        character = db.get_character(character_id, message.from_user.id)
        if not character:
            result_text = "Ese personaje no te pertenece o ya no existe."
        elif action == "friend_add":
            result = request_friend(db, message.from_user.id, message.text.strip())
            result_text = {"sent":"Solicitud de amistad enviada.","accepted":"La solicitud mutua se aceptó; ahora son amigos.",
                "already_friends":"Ya son amigos.","already_pending":"Ya enviaste una solicitud a esa cuenta.",
                "not_found":"No encuentro esa cuenta. Debe haber iniciado el bot y tener un @usuario.",
                "self":"No puedes añadirte a ti mismo.","blocked":"No se puede enviar esa solicitud."}.get(result,"No se pudo procesar la solicitud.")
        else:
            result = register_referral(db, message.from_user.id, message.text.strip())
            result_text = {"registered":"Código registrado. Ambos recibirán 100 monedas cuando tu primer personaje alcance nivel 5.",
                "self":"No puedes usar tu propio código.","already_registered":"Tu cuenta ya tiene un referido asignado.",
                "too_late":"Debes registrar el código antes de alcanzar nivel 5.","not_found":"Ese código no existe.",
                "user_missing":"Primero inicia el bot.","invalid":"Código inválido."}.get(result,"No se pudo registrar el código.")
        try:
            await message.bot.edit_message_text(chat_id=message.chat.id,
                message_id=int(community_pending["parent_message_id"]),
                text=f"🤝 <b>Comunidad</b>\n{html.escape(result_text)}",
                reply_markup=community_keyboard(character_id))
        except TelegramBadRequest:
            await message.answer(result_text, reply_markup=community_keyboard(character_id))
        prompt_id = community_pending.get("prompt_message_id")
        if prompt_id:
            try:
                await message.bot.delete_message(chat_id=message.chat.id,message_id=int(prompt_id))
            except TelegramBadRequest:
                pass
        return True
    pending = get_guild_text_input(db, message.from_user.id)
    prompt_message = getattr(message, "reply_to_message", None)
    decoded = None
    if prompt_message and prompt_message.from_user and prompt_message.from_user.is_bot:
        decoded = _decode_guild_input_marker(prompt_message.text or "")
    if decoded:
        action, character_id, parent_message_id = decoded
    elif pending:
        # Telegram/cliente puede no conservar el reply; el estado pendiente
        # permite completar la acción sin depender de reply_to_message.
        action = str(pending["action"])
        character_id = int(pending["character_id"])
        parent_message_id = int(pending["parent_message_id"])
        prompt_message = SimpleNamespace(
            message_id=pending.get("prompt_message_id"),
            from_user=SimpleNamespace(is_bot=True),
        )
    else:
        return False
    clear_guild_text_input(db, message.from_user.id)
    await _remove_name_input(message)

    character = db.get_character(character_id, message.from_user.id)
    notice = ""
    if not character:
        notice = "⛔ Ese personaje no te pertenece o ya no existe."
    elif action == "create":
        name = " ".join(message.text.split())
        if not 3 <= len(name) <= 24:
            notice = "⚠️ El nombre debe tener entre 3 y 24 caracteres."
        elif not can_use_reserved_name(db, message.from_user.id, name):
            notice = "⛔ " + RESERVED_NAME_MESSAGE
        else:
            guild_id = create_guild(db, character_id, name)
            notice = (
                f"✅ Gremio <b>{html.escape(name)}</b> creado."
                if guild_id is not None
                else "⚠️ No se pudo crear. Comprueba que el nombre no exista y que tu cuenta no pertenezca ya a otro gremio."
            )
    elif action == "chat":
        result = post_guild_message(
            db, character_id, message.from_user.id, message.text
        )
        if not result:
            notice = "⚠️ No se pudo enviar. Comprueba que sigas perteneciendo al gremio y que el mensaje no supere 400 caracteres."
        elif result.get("error") == "rate_limited":
            notice = "⏳ Has enviado demasiados mensajes. El límite es de cinco por minuto."
        else:
            payload = (
                f"🏰 <b>{html.escape(str(result['guild_name']))}</b>\n"
                f"<b>{html.escape(str(result['sender_name']))}:</b> "
                f"{html.escape(str(result['message']))}"
            )
            delivered = 0
            for recipient_id in result["recipients"]:
                try:
                    await message.bot.send_message(
                        int(recipient_id), payload, parse_mode="HTML"
                    )
                    delivered += 1
                except (TelegramForbiddenError, TelegramBadRequest):
                    continue
            notice = f"✅ Mensaje enviado a {delivered} miembro(s)."
    if action == "search" and character:
        query = " ".join(message.text.split())[:24]
        results = list_public_guilds(
            db, query=query, limit=GUILD_DIRECTORY_PAGE_SIZE + 1, offset=0
        )
        shown = results[:GUILD_DIRECTORY_PAGE_SIZE]
        screen = _guild_directory_text(
            shown, page=0, query=query,
            more_results=len(results) > GUILD_DIRECTORY_PAGE_SIZE,
        )
        markup = guild_directory_keyboard(character_id, shown)
        try:
            await message.bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=parent_message_id,
                text=screen,
                reply_markup=markup,
            )
        except TelegramBadRequest:
            await message.answer(screen, reply_markup=markup)
        try:
            await message.bot.delete_message(
                chat_id=message.chat.id,
                message_id=prompt_message.message_id,
            )
        except TelegramBadRequest:
            pass
        return True

    guild = get_guild_for_character(db, character_id) if character else None
    invites = incoming_guild_invites(db, message.from_user.id)
    screen = _guild_screen_text(guild, invites, notice or None)
    markup = guild_menu_keyboard(character_id, guild, invites)
    try:
        await message.bot.edit_message_text(
            chat_id=message.chat.id,
            message_id=parent_message_id,
            text=screen,
            reply_markup=markup,
        )
    except TelegramBadRequest:
        await message.answer(screen, reply_markup=markup)
    try:
        await message.bot.delete_message(
            chat_id=message.chat.id,
            message_id=prompt_message.message_id,
        )
    except TelegramBadRequest:
        pass
    return True


@router.callback_query(
    F.data.startswith("community:") | F.data.startswith("guild:")
)
async def community_guild_menu_callback(
    callback: CallbackQuery, db: GameDatabase
) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer("No pude identificar esta pantalla.", show_alert=True)
        return
    if callback.message.chat.type != "private":
        await callback.answer(
            "La Comunidad y los gremios se administran en el chat privado con el bot.",
            show_alert=True,
        )
        return
    parts = (callback.data or "").split(":")
    try:
        if parts[0] == "community" and len(parts) >= 3:
            character_id = int(parts[2])
        elif parts[0] == "guild" and len(parts) >= 3:
            if parts[1] == "invite" and len(parts) == 4 and parts[2] == "list":
                character_id = int(parts[3])
            elif parts[1] in ("kick", "leave") and len(parts) >= 4:
                character_id = int(parts[3])
            else:
                character_id = int(parts[2])
        else:
            raise ValueError
    except (TypeError, ValueError, IndexError):
        await callback.answer("Acción o personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return

    guild = get_guild_for_character(db, character_id)
    invites = incoming_guild_invites(db, callback.from_user.id)
    action = parts[1]

    if parts[0] == "community" and action == "open" and len(parts) == 3:
        text = "🤝 <b>Comunidad</b>\nAmigos, gremios, referidos y actividades del mundo."
        markup = community_keyboard(character_id)
        await callback.answer()
    elif parts[0] == "community" and action == "friends" and len(parts) == 3:
        friends = list_friends(db, callback.from_user.id)
        requests = incoming_friend_requests(db, callback.from_user.id)
        lines = ["👥 <b>Mis amigos</b>", f"Amigos: <b>{len(friends)}</b>"]
        for row in friends[:25]:
            name = row.get("first_name") or row.get("username") or "Jugador"
            suffix = f" · @{html.escape(row['username'])}" if row.get("username") else ""
            lines.append(f"• {html.escape(str(name))}{suffix}")
        if not friends:
            lines.append("Todavía no tienes amigos. Añade jugadores por su @usuario.")
        lines.append(f"\nSolicitudes recibidas: <b>{len(requests)}</b>")
        for row in requests[:15]:
            lines.append("• " + html.escape(str(row.get("first_name") or row.get("username") or "Jugador")))
        text = "\n".join(lines)
        markup = community_friends_keyboard(character_id, requests)
        await callback.answer()
    elif parts[0] == "community" and action == "friendadd" and len(parts) == 3:
        sent = await callback.message.answer(
            "Escribe el @usuario de Telegram de la persona que quieres añadir.",
            reply_markup=ForceReply(selective=True, input_field_placeholder="@usuario"),
        )
        set_community_text_input(db, callback.from_user.id, "friend_add", character_id,
                                 callback.message.message_id, sent.message_id)
        await callback.answer()
        return
    elif parts[0] == "community" and action == "friendaccept" and len(parts) == 4:
        try:
            requester_id = int(parts[3])
        except ValueError:
            await callback.answer("Solicitud inválida.", show_alert=True)
            return
        accepted = accept_friend(db, callback.from_user.id, requester_id)
        friends = list_friends(db, callback.from_user.id)
        requests = incoming_friend_requests(db, callback.from_user.id)
        text = ("🤝 Solicitud aceptada." if accepted else "La solicitud ya no está disponible.")
        text += f"\n\nAmigos: <b>{len(friends)}</b> · Pendientes: <b>{len(requests)}</b>"
        markup = community_friends_keyboard(character_id, requests)
        await callback.answer()
    elif parts[0] == "community" and action == "referral" and len(parts) == 3:
        code = get_referral_code(db, callback.from_user.id)
        text = (
            "🎟️ <b>Programa de referidos</b>\n"
            f"Tu código: <code>{html.escape(code or 'No disponible')}</code>\n"
            "Compártelo con alguien nuevo. Cuando su primer personaje alcance nivel 5, "
            "ambos reciben 100 monedas una sola vez."
        )
        markup = community_referral_keyboard(character_id)
        await callback.answer()
    elif parts[0] == "community" and action == "referraladd" and len(parts) == 3:
        sent = await callback.message.answer(
            "Escribe el código de referido que te compartieron.",
            reply_markup=ForceReply(selective=True, input_field_placeholder="Código de referido"),
        )
        set_community_text_input(db, callback.from_user.id, "referral", character_id,
                                 callback.message.message_id, sent.message_id)
        await callback.answer()
        return
    elif parts[0] == "community" and action == "events" and len(parts) == 3:
        events = list_community_events(db, 10)
        lines = ["🎉 <b>Eventos de la comunidad</b>"]
        if not events:
            lines.append("No hay eventos publicados por ahora.")
        for event in events:
            lines.append(
                f"\n<b>#{event['id']} · {html.escape(str(event['title']))}</b>"
                f"\n{html.escape(str(event['description']))}"
                f"\nInicio (UTC): {html.escape(str(event['starts_at']))}"
                f"\nNivel {event['min_level']}–{event['max_level']} · "
                f"{event['participant_count']}/{event['capacity']} plazas"
            )
        text = "\n".join(lines)
        markup = community_events_keyboard(character_id, events, callback.from_user.id)
        await callback.answer()
    elif parts[0] == "community" and action == "eventjoin" and len(parts) == 4:
        try:
            event_id = int(parts[3])
        except ValueError:
            await callback.answer("Evento inválido.", show_alert=True)
            return
        result = join_community_event(db, callback.from_user.id, character_id, event_id)
        notices = {"joined":"Te has apuntado al evento.","already_joined":"Ya estás apuntado.",
                   "full":"El evento ya no tiene plazas.","level":"Tu nivel no cumple los requisitos.",
                   "not_available":"El evento ya no está disponible.","not_owner":"Ese personaje no te pertenece."}
        events = list_community_events(db, 10)
        lines = ["🎉 <b>Eventos de la comunidad</b>", notices.get(result, "No se pudo completar la inscripción.")]
        for event in events:
            lines.append(
                f"\n<b>#{event['id']} · {html.escape(str(event['title']))}</b>"
                f"\nInicio (UTC): {html.escape(str(event['starts_at']))} · "
                f"{event['participant_count']}/{event['capacity']} plazas"
            )
        text = "\n".join(lines)
        markup = community_events_keyboard(character_id, events, callback.from_user.id)
        await callback.answer()
    elif action == "open" and len(parts) == 3:
        text = _guild_screen_text(guild, invites)
        markup = guild_menu_keyboard(character_id, guild, invites)
        await callback.answer()
    elif action == "directory" and len(parts) in (3, 4):
        try:
            page = max(0, int(parts[3])) if len(parts) == 4 else 0
        except ValueError:
            await callback.answer("Página inválida.", show_alert=True)
            return
        rows = list_public_guilds(
            db, limit=GUILD_DIRECTORY_PAGE_SIZE + 1,
            offset=page * GUILD_DIRECTORY_PAGE_SIZE,
        )
        shown = rows[:GUILD_DIRECTORY_PAGE_SIZE]
        text = _guild_directory_text(shown, page=page)
        markup = guild_directory_keyboard(
            character_id, shown, page,
            has_next=len(rows) > GUILD_DIRECTORY_PAGE_SIZE,
            has_previous=page > 0,
        )
        await callback.answer()
    elif action == "search" and len(parts) == 3:
        if guild:
            await callback.answer("Ya perteneces a un gremio.", show_alert=True)
            return
        await callback.answer()
        await _begin_guild_text_input(callback, db, "search", character_id)
        return
    elif action == "join" and len(parts) == 5:
        try:
            guild_id = int(parts[3])
            page = max(0, int(parts[4]))
        except ValueError:
            await callback.answer("Gremio inválido.", show_alert=True)
            return
        result = join_public_guild(db, callback.from_user.id, character_id, guild_id)
        current_guild = get_guild_for_character(db, character_id)
        if result == "joined" or (result == "already_in_guild" and current_guild):
            text = _guild_screen_text(
                current_guild, incoming_guild_invites(db, callback.from_user.id),
                "✅ Te has unido al gremio." if result == "joined" else "Ya perteneces a un gremio.",
            )
            markup = guild_menu_keyboard(
                character_id, current_guild,
                incoming_guild_invites(db, callback.from_user.id),
            )
        else:
            messages = {
                "already_in_guild": "Ya perteneces a otro gremio.",
                "full": "Ese gremio ya alcanzó su límite de miembros.",
                "not_available": "Ese gremio ya no está disponible.",
                "not_owner": "Ese personaje no te pertenece.",
                "character_missing": "No se encontró tu personaje.",
            }
            rows = list_public_guilds(
                db, limit=GUILD_DIRECTORY_PAGE_SIZE + 1,
                offset=page * GUILD_DIRECTORY_PAGE_SIZE,
            )
            shown = rows[:GUILD_DIRECTORY_PAGE_SIZE]
            text = _guild_directory_text(
                shown, page=page, notice=messages.get(result, "No se pudo unir al gremio.")
            )
            markup = guild_directory_keyboard(
                character_id, shown, page,
                has_next=len(rows) > GUILD_DIRECTORY_PAGE_SIZE,
                has_previous=page > 0,
            )
        await callback.answer()
    elif action == "create" and len(parts) == 3:
        if guild:
            await callback.answer("Ya perteneces a un gremio.", show_alert=True)
            return
        await callback.answer()
        await _begin_guild_text_input(callback, db, "create", character_id)
        return
    elif action == "accept" and len(parts) == 4:
        try:
            guild_id = int(parts[3])
        except ValueError:
            await callback.answer("Invitación inválida.", show_alert=True)
            return
        if accept_guild_invite(db, callback.from_user.id, character_id, guild_id):
            notice = "✅ Te has unido al gremio."
        else:
            notice = "⚠️ La invitación ya no es válida o tu personaje ya pertenece a un gremio."
        guild = get_guild_for_character(db, character_id)
        invites = incoming_guild_invites(db, callback.from_user.id)
        text = _guild_screen_text(guild, invites, notice)
        markup = guild_menu_keyboard(character_id, guild, invites)
        await callback.answer()
    elif action == "invite" and len(parts) == 4 and parts[2] == "list":
        if not guild or guild.get("member_role") not in ("leader", "officer"):
            await callback.answer("Solo el líder o un oficial puede invitar.", show_alert=True)
            return
        friends = list_friends(db, callback.from_user.id)
        text = "🤝 <b>Invitar amigos al gremio</b>\nSolo puedes invitar a personas que ya estén en tu lista de amigos."
        if not friends:
            text += "\n\nTodavía no tienes amigos disponibles para invitar."
        markup = guild_friends_keyboard(character_id, friends)
        await callback.answer()
    elif action == "invite" and len(parts) == 4:
        try:
            friend_id = int(parts[3])
        except ValueError:
            await callback.answer("Amigo inválido.", show_alert=True)
            return
        result = invite_guild_friend(db, character_id, friend_id)
        messages = {
            "sent": "✅ Invitación enviada.",
            "not_officer": "Solo el líder o un oficial puede invitar.",
            "not_friend": "Solo puedes invitar a un amigo aceptado.",
            "user_missing": "Esa cuenta todavía no ha iniciado el bot.",
            "already_in_guild": "Esa persona ya pertenece a un gremio.",
            "full": "El gremio alcanzó su límite de miembros.",
            "already_invited": "Ya existe una invitación pendiente.",
        }
        text = _guild_screen_text(
            get_guild_for_character(db, character_id),
            incoming_guild_invites(db, callback.from_user.id),
            messages.get(result, "No se pudo enviar la invitación."),
        )
        markup = guild_menu_keyboard(
            character_id, get_guild_for_character(db, character_id),
            incoming_guild_invites(db, callback.from_user.id),
        )
        await callback.answer()
    elif action == "members" and len(parts) == 3:
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        text = "👥 <b>Miembros del gremio</b>\nSelecciona a un miembro para ver las acciones disponibles."
        markup = guild_members_keyboard(character_id, guild["members"])
        await callback.answer()
    elif action == "member" and len(parts) == 4:
        try:
            target_id = int(parts[3])
        except ValueError:
            await callback.answer("Miembro inválido.", show_alert=True)
            return
        target = next(
            (row for row in guild["members"] if int(row["id"]) == target_id),
            None,
        ) if guild else None
        if not target:
            await callback.answer("Ese miembro ya no pertenece al gremio.", show_alert=True)
            return
        text = (
            f"👤 <b>{html.escape(str(target['name']))}</b>\n"
            f"Rango: <b>{_guild_role_label(target.get('role'))}</b> · "
            f"Nivel {int(target['level'])}"
        )
        if guild.get("member_role") == "leader":
            text += "\nEl líder puede promover o degradar oficiales y administrar miembros."
        elif guild.get("member_role") == "officer":
            text += "\nLos oficiales pueden invitar amigos y expulsar miembros, pero no cambiar rangos."
        else:
            text += "\nNo tienes permisos de administración."
        markup = guild_member_actions_keyboard(character_id, guild["member_role"], target)
        await callback.answer()
    elif action == "role" and len(parts) == 5:
        try:
            target_id = int(parts[3])
        except ValueError:
            await callback.answer("Miembro inválido.", show_alert=True)
            return
        result = set_guild_member_role(db, character_id, target_id, parts[4])
        labels = {
            "updated": "✅ Rango actualizado.",
            "not_leader": "Solo el líder puede cambiar rangos.",
            "self": "No puedes cambiar tu propio rango.",
            "leader": "No se puede cambiar el rango del líder.",
            "invalid_role": "Rango inválido.",
            "not_same_guild": "Ese personaje ya no pertenece al gremio.",
        }
        guild = get_guild_for_character(db, character_id)
        text = "👥 <b>Miembros del gremio</b>\n" + labels.get(result, "No se pudo cambiar el rango.")
        markup = guild_members_keyboard(character_id, guild["members"]) if guild else guild_menu_keyboard(character_id, None, invites)
        await callback.answer()
    elif action == "kick" and len(parts) == 5 and parts[2] == "confirm":
        try:
            target_id = int(parts[4])
        except ValueError:
            await callback.answer("Miembro inválido.", show_alert=True)
            return
        target = next(
            (row for row in guild["members"] if int(row["id"]) == target_id),
            None,
        ) if guild else None
        if not target or target.get("role") == "leader" or target_id == character_id:
            await callback.answer("No se puede expulsar a ese miembro.", show_alert=True)
            return
        text = f"⚠️ ¿Seguro que deseas expulsar a <b>{html.escape(str(target['name']))}</b> del gremio?"
        markup = guild_confirmation_keyboard(character_id, "kick", target_id)
        await callback.answer()
    elif action == "kick" and len(parts) == 5 and parts[2] == "yes":
        try:
            target_id = int(parts[4])
        except ValueError:
            await callback.answer("Miembro inválido.", show_alert=True)
            return
        result = kick_guild_member(db, character_id, target_id)
        notices = {
            "removed": "✅ El miembro ha sido expulsado.",
            "no_permission": "No tienes permiso para expulsar a ese miembro.",
            "self": "No puedes expulsarte a ti mismo.",
            "leader": "No se puede expulsar al líder.",
            "not_same_guild": "Ese personaje ya no pertenece a tu gremio.",
        }
        guild = get_guild_for_character(db, character_id)
        text = _guild_screen_text(guild, invites, notices.get(result, "No se pudo expulsar al miembro."))
        markup = guild_menu_keyboard(character_id, guild, invites)
        await callback.answer()
    elif action == "leave" and len(parts) == 4 and parts[2] == "confirm":
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        extra = (
            "\n\nComo líder, al salir el liderazgo pasará automáticamente al miembro con más antigüedad."
            if guild.get("member_role") == "leader" else ""
        )
        text = "⚠️ ¿Seguro que deseas abandonar el gremio?" + extra
        markup = guild_confirmation_keyboard(character_id, "leave")
        await callback.answer()
    elif action == "leave" and len(parts) == 4 and parts[2] == "yes":
        result = leave_guild(db, character_id)
        notices = {
            "left": "Has salido del gremio.",
            "leadership_transferred": "Has salido y el liderazgo pasó al miembro con más antigüedad.",
            "disbanded": "Eras el último miembro; el gremio se ha cerrado.",
            "not_member": "No perteneces a un gremio.",
        }
        guild = get_guild_for_character(db, character_id)
        invites = incoming_guild_invites(db, callback.from_user.id)
        text = _guild_screen_text(guild, invites, notices.get(result, "No se pudo salir del gremio."))
        markup = guild_menu_keyboard(character_id, guild, invites)
        await callback.answer()
    elif action == "bank" and len(parts) == 3:
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        text = _guild_bank_text(db, character_id)
        markup = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="↩️ Volver al gremio", callback_data=f"guild:open:{character_id}")
        ]])
        await callback.answer()
    elif action == "events" and len(parts) == 3:
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        text = _guild_events_text(db, character_id)
        rows: list[list[InlineKeyboardButton]] = []
        officer = guild.get("member_role") in ("leader", "officer")
        for event in list_guild_events(db, int(guild["id"]), character_id, 12):
            if event["status"] != "active":
                continue
            if not event.get("joined"):
                rows.append([InlineKeyboardButton(
                    text=f"✅ Apuntarme: {str(event['title'])[:28]}",
                    callback_data=f"guild:evjoin:{character_id}:{int(event['id'])}",
                )])
            if officer:
                rows.append([InlineKeyboardButton(
                    text=f"✖️ Cancelar: {str(event['title'])[:28]}",
                    callback_data=f"guild:evcancel:{character_id}:{int(event['id'])}",
                )])
        rows.append([InlineKeyboardButton(
            text="↩️ Volver al gremio", callback_data=f"guild:open:{character_id}"
        )])
        markup = InlineKeyboardMarkup(inline_keyboard=rows)
        await callback.answer()
    elif action == "evjoin" and len(parts) == 4:
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        try:
            event_id = int(parts[3])
        except ValueError:
            await callback.answer("Evento inválido.", show_alert=True)
            return
        result = join_guild_event(db, character_id, event_id)
        notice = ("✅ Te apuntaste al evento." if result == "joined"
                  else GUILD_EVENT_ERRORS.get(result, "No se pudo completar la inscripción."))
        text = _guild_events_text(db, character_id, notice)
        markup = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="↩️ Volver al gremio", callback_data=f"guild:open:{character_id}")
        ]])
        await callback.answer()
    elif action == "evcancel" and len(parts) == 4:
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        try:
            event_id = int(parts[3])
        except ValueError:
            await callback.answer("Evento inválido.", show_alert=True)
            return
        result = cancel_guild_event(db, character_id, event_id)
        notice = ("✖️ Evento cancelado." if result == "cancelled"
                  else GUILD_EVENT_ERRORS.get(result, "No se pudo cancelar el evento."))
        text = _guild_events_text(db, character_id, notice)
        markup = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="↩️ Volver al gremio", callback_data=f"guild:open:{character_id}")
        ]])
        await callback.answer()
    elif action == "chat" and len(parts) == 3:
        if not guild:
            await callback.answer("No perteneces a un gremio.", show_alert=True)
            return
        await callback.answer()
        await _begin_guild_text_input(callback, db, "chat", character_id)
        return
    elif action == "history" and len(parts) == 3:
        rows = recent_guild_messages(db, character_id, 15)
        lines = ["📜 <b>Historial del gremio</b>"]
        if rows:
            lines.extend(
                f"• <b>{html.escape(str(row['sender_name']))}:</b> "
                f"{html.escape(str(row['message']))}"
                for row in rows
            )
        else:
            lines.append("Todavía no hay mensajes o no perteneces a un gremio.")
        text = "\n".join(lines)
        markup = guild_history_keyboard(character_id)
        await callback.answer()
    else:
        await callback.answer("Esta opción no está disponible.", show_alert=True)
        return

    await _edit_screen(callback.message, text, markup)


async def _show_dungeons(message: Message, db: GameDatabase, character: dict, *, edit: bool = False, page: int = 0) -> None:
    from dungeon_data import (
        DUNGEON_DIFFICULTIES, available_dungeons, available_world_bosses,
    )
    from party_roles import analyze_party

    back = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character['id']}")
    ]])
    level = int(character["level"])
    # Paginación de cinco mazmorras: las 60 están disponibles en Telegram
    # sin sobrepasar el límite de botones de un teclado inline.
    all_available = available_dungeons(level)
    page_size = 5
    page_count = max(1, (len(all_available) + page_size - 1) // page_size)
    page = max(0, min(int(page), page_count - 1))
    available = all_available[page * page_size:(page + 1) * page_size]
    bosses = available_world_bosses(level)
    group = get_group_for_character(db, int(character["id"]))
    composition = analyze_party(group["members"] if group else [])
    lines = [
        "🏰 <b>Mazmorras y jefes de mundo</b>",
        f"Personaje: <b>{html.escape(character['name'])}</b> · Nivel {level}",
        "",
        "<b>Grupo obligatorio de cinco:</b> 1 Tanque + 1 Sanador + 3 DPS recomendados.",
        f"Grupo actual: {len(group['members']) if group else 0}/5",
        f"Página de mazmorras: {page + 1}/{page_count} · {len(all_available)} desbloqueadas",
    ]
    if composition["issues"]:
        lines.extend("⚠️ " + html.escape(issue) for issue in composition["issues"])
    elif not composition["ideal"]:
        lines.append(
            f"⚠️ Daño del grupo reducido a {round(composition['damage_multiplier'] * 100)}% por falta de DPS."
        )
    else:
        lines.append("✅ Composición equilibrada.")
    buttons = []

    for activity in available + bosses:
        title = activity["name"]
        if activity.get("world_boss"):
            lines.append(f"\n🌋 <b>Jefe de mundo: {html.escape(title)}</b> · Nivel {activity['min_level']}")
        else:
            lines.append(f"\n🏰 <b>{html.escape(title)}</b> · Nivel {activity['min_level']}")
        lines.append(html.escape(activity["description"]))
        for difficulty_id, mode in DUNGEON_DIFFICULTIES.items():
            required = max(int(activity["min_level"]), int(mode["min_level"]))
            if level >= required:
                buttons.append([InlineKeyboardButton(
                    text=f"{'🌋' if activity.get('world_boss') else '⚔️'} {title} · {mode['name']}",
                    callback_data=f"dungeon:confirm:{character['id']}:{activity['id']}:{difficulty_id}",
                )])
            else:
                lines.append(f"   • {mode['name']}: se desbloquea en nivel {required}.")
    lines.append(
        "\nSin cinco miembros, un Tanque y un Sanador no se puede iniciar. "
        "Si falta daño, la expedición se alarga y aumenta el riesgo de derrota."
    )
    if page > 0:
        buttons.append([InlineKeyboardButton(
            text="⬅️ Mazmorras anteriores",
            callback_data=f"dungeon:page:{character['id']}:{page - 1}",
        )])
    if page + 1 < page_count:
        buttons.append([InlineKeyboardButton(
            text="Mazmorras siguientes ➡️",
            callback_data=f"dungeon:page:{character['id']}:{page + 1}",
        )])
    buttons.append([InlineKeyboardButton(
        text="↩️ Volver al personaje", callback_data=f"char:{character['id']}"
    )])
    await _render_screen(
        message, "\n".join(lines),
        InlineKeyboardMarkup(inline_keyboard=buttons), edit=edit,
    )


@router.message(Command("mazmorras"))
async def dungeons_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    _register_message_user(message, db)
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("Primero crea un personaje con /start.")
        return
    await _show_dungeons(message, db, character)


@router.callback_query(F.data.startswith("dungeon:list:"))
async def dungeon_list_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    try:
        character_id = int((callback.data or "").rsplit(":", 1)[1])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    await callback.answer()
    await _show_dungeons(callback.message, db, character, edit=True)


@router.callback_query(F.data.startswith("dungeon:page:"))
async def dungeon_page_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    parts = (callback.data or "").split(":")
    if len(parts) != 4:
        await callback.answer("Página inválida.", show_alert=True)
        return
    try:
        character_id, page = int(parts[2]), int(parts[3])
    except ValueError:
        await callback.answer("Página inválida.", show_alert=True)
        return
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    await callback.answer()
    await _show_dungeons(callback.message, db, character, edit=True, page=page)


@router.callback_query(F.data.startswith("dungeon:confirm:"))
async def dungeon_confirm_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    parts = (callback.data or "").split(":")
    if len(parts) != 5:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    try:
        character_id = int(parts[2])
    except ValueError:
        await callback.answer("Personaje inválido.", show_alert=True)
        return
    activity_id, difficulty = parts[3], parts[4]
    character = db.get_character(character_id, callback.from_user.id)
    if not character:
        await callback.answer("Ese personaje no te pertenece.", show_alert=True)
        return
    from dungeon_data import ALL_DUNGEON_ACTIVITIES, DUNGEON_DIFFICULTIES
    from party_roles import analyze_party, ROLE_NAMES, role_for_class

    activity = ALL_DUNGEON_ACTIVITIES.get(activity_id)
    mode = DUNGEON_DIFFICULTIES.get(difficulty)
    if not activity or not mode:
        await callback.answer("Mazmorra, jefe de mundo o dificultad inválida.", show_alert=True)
        return
    group = get_group_for_character(db, character_id)
    members = group["members"] if group else []
    composition = analyze_party(members)
    required_level = max(int(activity["min_level"]), int(mode["min_level"]))
    lines = [
        f"{'🌋' if activity.get('world_boss') else '🏰'} <b>{html.escape(activity['name'])} · {html.escape(mode['name'])}</b>",
        f"Personaje: <b>{html.escape(character['name'])}</b> · Nivel {character['level']}",
        f"Nivel requerido: {required_level}",
        "",
        f"Grupo: {len(members)}/5" if group else "No tienes grupo creado.",
    ]
    if members:
        lines.extend(
            f"• {html.escape(member['name'])} · {html.escape(ROLE_NAMES.get(role_for_class(member['class_id']), 'DPS'))}"
            for member in members
        )
    if composition["issues"]:
        lines.extend("\n⚠️ " + html.escape(issue) for issue in composition["issues"])
    elif not composition["ideal"]:
        lines.append(
            f"\n⚠️ Daño grupal reducido a {round(composition['damage_multiplier'] * 100)}% por falta de DPS."
        )
    else:
        lines.append("\n✅ Composición equilibrada: tanque, sanador y tres DPS.")
    if not group:
        lines.append("\nCrea un grupo e invita a cuatro amigos.")
    elif int(group["leader_character_id"]) != character_id:
        lines.append("\nSolo el líder del grupo puede iniciar la expedición.")
    elif int(character["level"]) < required_level:
        lines.append("\nTodavía no alcanzas el nivel requerido.")
    elif composition["ready"]:
        lines.append("\nLa expedición se resuelve automáticamente; el sanador protege al aliado más herido.")
    await callback.answer()
    buttons = []
    can_start = bool(
        group
        and int(group["leader_character_id"]) == character_id
        and int(character["level"]) >= required_level
        and composition["ready"]
    )
    if can_start:
        buttons.append([InlineKeyboardButton(
            text="⚔️ Entrar con el grupo",
            callback_data=f"dungeon:start:{character_id}:{activity_id}:{difficulty}",
        )])
    buttons.append([InlineKeyboardButton(
        text="✖️ Cancelar", callback_data=f"dungeon:list:{character_id}"
    )])
    await _edit_screen(
        callback.message, "\n".join(lines),
        InlineKeyboardMarkup(inline_keyboard=buttons),
    )


@router.callback_query(F.data.startswith("dungeon:start:"))
async def dungeon_start_callback(callback: CallbackQuery, db: GameDatabase) -> None:
    if not callback.from_user or not callback.message:
        await callback.answer()
        return
    parts = callback.data.split(":")
    if len(parts) == 5:
        try:
            character_id = int(parts[2])
        except ValueError:
            await callback.answer("Personaje inválido.", show_alert=True)
            return
        dungeon_id, difficulty = parts[3], parts[4]
        character = db.get_character(character_id, callback.from_user.id)
        if not character:
            await callback.answer("Ese personaje no te pertenece.", show_alert=True)
            return
    elif len(parts) == 4:
        # Botones antiguos sin personaje explícito.
        dungeon_id, difficulty = parts[2], parts[3]
        character = _first_character_for_user(db, callback.from_user.id)
        if not character:
            await callback.answer("Primero crea un personaje.", show_alert=True)
            return
    else:
        await callback.answer("Solicitud inválida.", show_alert=True)
        return
    from dungeon_data import ALL_DUNGEON_ACTIVITIES
    from party_roles import analyze_party

    if dungeon_id not in ALL_DUNGEON_ACTIVITIES:
        await callback.answer("Mazmorra o jefe de mundo inexistente.", show_alert=True)
        return
    group = get_group_for_character(db, character["id"])
    if not group:
        await callback.answer("No puedes entrar en solitario. Crea un grupo e invita a cuatro jugadores.", show_alert=True)
        return
    if int(group["leader_character_id"]) != int(character["id"]):
        await callback.answer("Solo el líder del grupo puede iniciar la expedición.", show_alert=True)
        return
    member_ids = [int(member["id"]) for member in group["members"]]
    if len(member_ids) != 5:
        await callback.answer(
            f"El grupo debe tener exactamente cinco jugadores. Ahora tiene {len(member_ids)}.",
            show_alert=True,
        )
        return
    composition = analyze_party(group["members"])
    if not composition["ready"]:
        await callback.answer("Composición insuficiente: " + " ".join(composition["issues"]), show_alert=True)
        return
    for member_id in member_ids:
        battle = db.get_battle(member_id)
        if battle and battle.get("status") == "active":
            await callback.answer("Todos los integrantes deben terminar sus combates antes de entrar.", show_alert=True)
            return
    from dungeon_engine import simulate_dungeon

    seed = int(datetime.now(timezone.utc).timestamp())
    try:
        result = simulate_dungeon(db, member_ids, dungeon_id, difficulty, seed=seed)
    except ValueError as exc:
        await callback.answer(str(exc), show_alert=True)
        return
    run_id = save_dungeon_run(db, int(group["id"]), dungeon_id, difficulty, seed, result)
    if run_id is None:
        await callback.answer("No se pudo registrar la expedición. Espera unos minutos antes de repetirla.", show_alert=True)
        return
    claimed = []
    for member_id in member_ids:
        reward = claim_dungeon_rewards(db, run_id, member_id)
        if reward:
            claimed.append(reward)
    await callback.answer("Expedición finalizada.")
    lines = [
        f"{'🏆' if result['success'] else '💀'} <b>{html.escape(result['dungeon_name'])} · {html.escape(result['difficulty_name'])}</b>",
        f"Informe #{run_id} · {'Victoria' if result['success'] else 'Derrota'}",
    ]
    for encounter in result["encounters"]:
        icon = "👑" if encounter.get("rank") == "boss" else "⚔️"
        lines.append(
            f"{icon} {html.escape(encounter['enemy_name'])}: "
            f"{'superado' if encounter['outcome'] == 'won' else 'no superado'} "
            f"({encounter['rounds']} rondas)"
        )
    lines.append("\n<b>Resultado del grupo</b>")
    for reward in claimed:
        member = next((entry for entry in group["members"] if int(entry["id"]) == reward["character_id"]), None)
        name = member["name"] if member else f"Personaje {reward['character_id']}"
        line = (
            f"• {html.escape(name)} · {reward['hp_remaining']} salud restante"
            f" · +{reward['xp']} XP · +{reward['gold']} monedas"
        )
        if reward.get("item_id"):
            item = get_item(reward["item_id"]) or {"name": reward["item_id"]}
            line += f" · 🎁 {html.escape(item['name'])}"
        lines.append(line)
    if not result["success"]:
        lines.append("\nEl grupo no superó todos los encuentros. No se entregó botín ni experiencia.")
    elif claimed:
        lines.append("\nLas primeras cuatro victorias del día dan recompensa completa; después, la mitad de experiencia y oro.")
    await _edit_screen(
        callback.message, "\n".join(lines),
        InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏰 Mazmorras", callback_data=f"dungeon:list:{character['id']}")],
            [InlineKeyboardButton(text="↩️ Volver al personaje", callback_data=f"char:{character['id']}")],
        ]),
    )


@router.message(Command("reclamarmazmorra"))
async def dungeon_claim_command(message: Message, db: GameDatabase) -> None:
    if not message.from_user:
        return
    character = _first_character_for_user(db, message.from_user.id)
    if not character:
        await message.answer("No tienes personajes.")
        return
    pending = unclaimed_dungeon_rewards(db, character["id"])
    if not pending:
        await message.answer("No tienes recompensas de mazmorra pendientes.")
        return
    lines = ["🎁 <b>Recompensas de expedición</b>"]
    for row in pending:
        reward = claim_dungeon_rewards(db, int(row["run_id"]), character["id"])
        if not reward:
            continue
        line = (
            f"• Expedición #{reward['run_id']} · +{reward['xp']} XP · "
            f"+{reward['gold']} monedas · {reward['hp_remaining']} salud al terminar"
        )
        if reward.get("item_id"):
            item = get_item(reward["item_id"]) or {"name": reward["item_id"]}
            line += f" · {html.escape(item['name'])}"
        lines.append(line)
    await message.answer("\n".join(lines))


@router.message(F.text.startswith("/"))
async def unknown_command(message: Message) -> None:
    await message.answer(
        "No reconozco ese comando. Usa /ayuda para ver los comandos o /menu para abrir tus personajes."
    )
