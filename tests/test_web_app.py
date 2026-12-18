"""App web: enlace de cuenta, sesión, permisos y núcleo jugable."""
import asyncio
import time

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import game_service as svc
from admin_system import set_suspension
from database import GameDatabase
from web_app import register_web_routes
from web_auth import (
    create_link_code,
    create_session,
    redeem_link_code,
    revoke_session,
    session_account,
)

OWNER = 111_000_111
PLAYER = 222_000_222
OTHER = 333_000_333


@pytest.fixture()
def db(tmp_path):
    database = GameDatabase(tmp_path / "web.sqlite3")
    database.initialize()
    return database


def make_hero(db, telegram_id=PLAYER, name="HeroeWeb", class_id="bastion"):
    db.upsert_user(telegram_id, f"user{telegram_id}", "Jugador")
    return db.create_character(telegram_id, name, "pacto", "auralis", class_id)


# --- Enlace y sesión -------------------------------------------------------

def test_link_code_redeems_once_and_session_works(db):
    make_hero(db)
    code = create_link_code(db, PLAYER)
    result = redeem_link_code(db, code.lower().replace("-", " "))
    assert result and result["telegram_id"] == PLAYER
    assert session_account(db, result["token"]) == PLAYER
    # Un solo uso: el mismo código no vuelve a entrar.
    assert redeem_link_code(db, code) is None
    # Salir revoca la sesión.
    assert revoke_session(db, result["token"])
    assert session_account(db, result["token"]) is None


def test_link_code_expires_and_new_code_invalidates_old(db):
    make_hero(db)
    old = create_link_code(db, PLAYER, now=1_000.0)
    new = create_link_code(db, PLAYER, now=1_001.0)
    assert redeem_link_code(db, old, now=1_002.0) is None
    assert redeem_link_code(db, new, now=1_002.0) is not None
    expired = create_link_code(db, PLAYER, now=2_000.0)
    assert redeem_link_code(db, expired, now=2_000.0 + 601) is None


def test_suspended_account_cannot_link_or_use_session(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    make_hero(db)
    code = create_link_code(db, PLAYER)
    result = redeem_link_code(db, code)
    assert result
    set_suspension(db, OWNER, PLAYER, True, "prueba", "key-suspend-web")
    assert session_account(db, result["token"]) is None
    code2 = create_link_code(db, PLAYER)
    assert redeem_link_code(db, code2) is None


def test_owner_tag_and_rank_in_account_state(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    make_hero(db, OWNER, "NandoWeb")
    state = svc.account_state(db, OWNER)
    assert state["rank"] == "owner" and state["is_owner"]
    assert state["characters"][0]["display_name"].endswith("👑 Owner")
    make_hero(db, PLAYER, "NormalWeb")
    state = svc.account_state(db, PLAYER)
    assert state["rank"] is None
    assert "Owner" not in state["characters"][0]["display_name"]


# --- Servicio: propiedad, inventario, combate, misiones, mercado ----------

def test_service_rejects_other_players_character(db):
    hero = make_hero(db)
    make_hero(db, OTHER, "AjenoWeb")
    with pytest.raises(svc.ServiceError):
        svc.character_detail(db, OTHER, hero)
    with pytest.raises(svc.ServiceError):
        svc.equip(db, OTHER, hero, "rusty_sword")
    with pytest.raises(svc.ServiceError):
        svc.start_fight(db, OTHER, hero, "road_wolf")


def test_inventory_equip_unequip_and_bank(db):
    hero = make_hero(db)
    view = svc.inventory_view(db, PLAYER, hero)
    assert view["items"], "el kit inicial debe estar en la mochila"
    weapon = next(i for i in view["items"] if i["slot"] == "weapon")
    view = svc.equip(db, PLAYER, hero, weapon["item_id"])
    equipped = {s["slot"]: s["item"] for s in view["equipment"]}
    assert equipped["weapon"]["item_id"] == weapon["item_id"]
    view = svc.unequip(db, PLAYER, hero, "weapon")
    equipped = {s["slot"]: s["item"] for s in view["equipment"]}
    assert equipped["weapon"] is None
    view = svc.move_to_bank(db, PLAYER, hero, weapon["item_id"], 1, True)
    assert any(i["item_id"] == weapon["item_id"] for i in view["bank"])


def test_combat_flow_and_rewards(db, monkeypatch):
    hero = make_hero(db)
    explore = svc.explore_view(db, PLAYER, hero)
    assert explore["enemies"] and explore["battle"] is None
    enemy_id = explore["enemies"][0]["enemy_id"]
    started = svc.start_fight(db, PLAYER, hero, enemy_id)
    assert started["battle"]["round"] == 1
    # No se puede iniciar otro combate encima.
    with pytest.raises(svc.ServiceError):
        svc.start_fight(db, PLAYER, hero, enemy_id)
    outcome = None
    for _ in range(60):
        result = svc.battle_action(db, PLAYER, hero, "attack")
        outcome = result["outcome"]
        if outcome != "active":
            break
    assert outcome in ("won", "lost")
    assert db.get_battle(hero)["status"] != "active"


def test_quest_accept_investigate_and_report(db):
    hero = make_hero(db)
    board = svc.quest_board(db, PLAYER, hero)
    first = next(q for q in board["quests"] if q["quest_id"] == "caravana_01")
    assert first["unlocked"] and first["status"] is None
    svc.accept_quest(db, PLAYER, hero, "caravana_01")
    # Entregar antes de investigar se rechaza.
    with pytest.raises(svc.ServiceError):
        svc.report_quest(db, PLAYER, hero, "caravana_01")
    svc.investigate_quest(db, PLAYER, hero, "caravana_01")
    svc.choose_quest(db, PLAYER, hero, "caravana_01", "tracks")
    gold_before = db.get_character(hero, PLAYER)["gold"]
    result = svc.report_quest(db, PLAYER, hero, "caravana_01")
    assert result["gold_reward"] > 0
    assert db.get_character(hero, PLAYER)["gold"] > gold_before
    # No se cobra dos veces.
    with pytest.raises(svc.ServiceError):
        svc.report_quest(db, PLAYER, hero, "caravana_01")


def test_market_sell_buy_and_cancel(db):
    hero = make_hero(db)
    buyer = make_hero(db, OTHER, "CompradorWeb")
    with db.connection() as conn:
        conn.execute("UPDATE characters SET gold=500 WHERE id=?", (buyer,))
    item_id = svc.inventory_view(db, PLAYER, hero)["items"][0]["item_id"]
    listing = svc.market_sell(db, PLAYER, hero, item_id, 1, 40)
    # El vendedor no puede comprarse a sí mismo.
    with pytest.raises(svc.ServiceError):
        svc.market_buy(db, PLAYER, hero, listing["listing_id"])
    bought = svc.market_buy(db, OTHER, buyer, listing["listing_id"])
    assert bought["item"]["item_id"] == item_id
    # Retirar una oferta propia devuelve el objeto.
    item2 = svc.inventory_view(db, PLAYER, hero)["items"][0]["item_id"]
    listing2 = svc.market_sell(db, PLAYER, hero, item2, 1, 30)
    svc.market_cancel(db, PLAYER, hero, listing2["listing_id"])
    view = svc.inventory_view(db, PLAYER, hero)
    assert any(i["item_id"] == item2 for i in view["items"])


def test_market_npc_sell_service_and_orders(db):
    hero = make_hero(db)
    view = svc.market_view(db, PLAYER, hero)
    assert len(view["npc_merchants"]) == 4
    assert view["npc_orders"], "debe haber pedidos diarios de NPC"
    sellable = next(i for i in view["inventory"] if i.get("npc_prices"))
    npc_id = next(m["id"] for m in view["npc_merchants"])
    result = svc.market_npc_sell(db, PLAYER, hero, sellable["item_id"], 1, npc_id)
    assert "Vendiste" in result["message"]
    order = view["npc_orders"][0]
    db.add_item(hero, order["item_id"], order["remaining"])
    ordered = svc.market_npc_sell(
        db, PLAYER, hero, order["item_id"], order["remaining"],
        order["npc_id"], order["order_id"],
    )
    assert ordered["sale"]["order_id"] == order["order_id"]
    assert "npc_gold_today" in svc.market_view(db, PLAYER, hero)
    with pytest.raises(svc.ServiceError):
        svc.market_npc_sell(db, PLAYER, hero, "no_existe", 1, npc_id)


def test_guild_bank_level_and_events_service(db):
    hero = make_hero(db)
    svc.guild_create(db, PLAYER, hero, "Gremio Servicio")
    guild = svc.guild_view(db, PLAYER, hero)["guild"]
    assert guild["level"] == 1 and guild["member_limit"] == 30
    assert guild["perks"] and guild["bank_gold"] == 0
    with db.connection() as conn:
        conn.execute("UPDATE characters SET gold=3000 WHERE id=?", (hero,))
    donated = svc.guild_donate_gold(db, PLAYER, hero, 1200)
    assert "XP de gremio" in donated["message"]
    guild = svc.guild_view(db, PLAYER, hero)["guild"]
    assert guild["level"] == 2 and guild["bank_gold"] == 1200 and guild["member_limit"] == 35

    event = svc.guild_event_create(db, PLAYER, hero, "Meta comun", "Donar", "donation", 200, 24)
    svc.guild_event_signup(db, PLAYER, hero, event["event_id"])
    completed = svc.guild_donate_gold(db, PLAYER, hero, 200)
    assert "Evento de gremio completado" in completed["message"]
    events = svc.guild_view(db, PLAYER, hero)["events"]
    assert events[0]["id"] == event["event_id"] and events[0]["status"] == "completed"
    svc.guild_notice_set(db, PLAYER, hero, "Aviso web")
    assert svc.guild_view(db, PLAYER, hero)["guild"]["notice"] == "Aviso web"
    taken = svc.guild_take_gold(db, PLAYER, hero, 100)
    assert "Retiraste" in taken["message"]


def test_create_character_reserved_ank(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    db.upsert_user(PLAYER, "p", "P")
    with pytest.raises(svc.ServiceError):
        svc.create_character(db, PLAYER, "Lord ANK", "pacto", "auralis", "bastion")
    db.upsert_user(OWNER, "nando", "Nando")
    created = svc.create_character(db, OWNER, "ANK", "pacto", "auralis", "bastion")
    assert created["name"] == "ANK"


# --- HTTP: rutas, cookie, CSRF ---------------------------------------------

def _run_client(db, scenario):
    async def main():
        app = web.Application()
        app["db"] = db
        register_web_routes(app)
        client = TestClient(TestServer(app))
        await client.start_server()
        try:
            await scenario(client)
        finally:
            await client.close()
    asyncio.run(main())


def test_http_app_shell_and_auth_flow(db):
    hero = make_hero(db)
    code = create_link_code(db, PLAYER)

    async def scenario(client):
        shell = await client.get("/app")
        assert shell.status == 200
        assert "GAME ANK" in await shell.text()
        # Sin sesión, la API rechaza.
        denied = await client.get("/api/me")
        assert denied.status == 401
        # Código malo.
        bad = await client.post("/api/auth/link", json={"code": "XXXX-XXXX"})
        assert bad.status == 401
        # Enlace correcto: cookie de sesión.
        ok = await client.post("/api/auth/link", json={"code": code})
        assert ok.status == 200
        assert "game_ank_session" in ok.cookies
        # La cookie es Secure (Render sirve HTTPS); en la prueba local se
        # pasa a mano porque el cliente de pruebas usa HTTP.
        client.session.cookie_jar.update_cookies(
            {"game_ank_session": ok.cookies["game_ank_session"].value})
        me = await client.get("/api/me")
        assert me.status == 200
        assert (await me.json())["characters"][0]["id"] == hero
        # POST sin cabecera CSRF se rechaza.
        no_csrf = await client.post(
            f"/api/characters/{hero}/fight/flee", json={})
        assert no_csrf.status == 403
        # Personaje ajeno: 404.
        other = await client.get("/api/characters/999999")
        assert other.status == 404
        # Arte del jefe servido y protegido contra rutas fuera de assets.
        art = await client.get("/app/assets/bosses/chamber_sentinel.webp")
        assert art.status == 200
        assert art.headers["Content-Type"] == "image/webp"
        escape = await client.get("/app/assets/../database.py")
        assert escape.status in (400, 404)

    _run_client(db, scenario)


def test_http_friend_search_request_and_accept_for_email_accounts(db):
    db.upsert_user(-601, None, None)
    db.create_character(-601, "LunaHTTP", "pacto", "auralis", "bastion")
    db.upsert_user(-602, None, None)
    db.create_character(-602, "DragonHTTP", "pacto", "auralis", "bastion")
    first = create_session(db, -601)
    second = create_session(db, -602)

    async def scenario(client):
        client.session.cookie_jar.update_cookies(
            {"game_ank_session": first["token"]})
        search = await client.get("/api/friends/search?q=dragon")
        assert search.status == 200
        assert (await search.json())["results"][0]["identifier"] == "DragonHTTP"
        sent = await client.post("/api/friends/request",
                                 headers={"X-Game-Ank": "1"},
                                 json={"username": "DragonHTTP"})
        assert sent.status == 200
        client.session.cookie_jar.update_cookies(
            {"game_ank_session": second["token"]})
        inbox = await client.get("/api/friends")
        assert (await inbox.json())["requests"][0]["character_name"] == "LunaHTTP"
        accepted = await client.post("/api/friends/accept",
                                     headers={"X-Game-Ank": "1"},
                                     json={"username": "LunaHTTP"})
        assert accepted.status == 200
        assert (await accepted.json())["friends"][0]["character_name"] == "LunaHTTP"

    _run_client(db, scenario)


def test_http_suspended_session_rejected(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    make_hero(db)
    code = create_link_code(db, PLAYER)

    async def scenario(client):
        ok = await client.post("/api/auth/link", json={"code": code})
        assert ok.status == 200
        client.session.cookie_jar.update_cookies(
            {"game_ank_session": ok.cookies["game_ank_session"].value})
        set_suspension(db, OWNER, PLAYER, True, "prueba", "key-suspend-http")
        denied = await client.get("/api/me")
        assert denied.status == 401

    _run_client(db, scenario)


# --- Mazmorra, social, eventos y administración web -------------------------

def _set_level(db, character_id, level):
    with db.connection() as conn:
        conn.execute("UPDATE characters SET level=? WHERE id=?",
                     (level, character_id))
        conn.execute(
            "UPDATE character_stats SET hp=max_hp WHERE character_id=?",
            (character_id,))


def test_email_only_players_can_search_and_add_friends_in_web_service(db):
    # Cuentas creadas por correo: IDs internos negativos, sin username de Telegram.
    db.upsert_user(-501, None, None)
    db.create_character(-501, "LunaWeb", "pacto", "auralis", "bastion")
    db.upsert_user(-502, None, None)
    db.create_character(-502, "DragonWeb", "pacto", "auralis", "bastion")

    found = svc.friend_search(db, -501, "dragon")
    assert found["results"][0]["identifier"] == "DragonWeb"
    sent = svc.friend_request(db, -501, "DragonWeb")
    assert sent["message"] == "Solicitud enviada."
    pending = svc.friends_view(db, -502)
    assert pending["requests"][0]["character_name"] == "LunaWeb"
    svc.friend_accept(db, -502, "LunaWeb")
    assert svc.friends_view(db, -501)["friends"][0]["character_name"] == "DragonWeb"


def test_dungeon_view_and_run_rejects_solo_entry(db):
    hero = make_hero(db)
    _set_level(db, hero, 5)
    view = svc.dungeon_view(db, PLAYER, hero)
    camera = next(dungeon for dungeon in view["dungeons"] if dungeon["id"] == "camera_cartografica")
    assert camera["name"] == "Cámara Cartográfica"
    assert camera["art"].endswith("chamber_sentinel.webp")
    assert camera["difficulties"][0]["unlocked"]
    with pytest.raises(svc.ServiceError, match="cinco jugadores"):
        svc.run_dungeon(db, PLAYER, hero, "camera_cartografica", "normal")


def test_dungeon_service_runs_with_five_valid_roles(db):
    from community_systems import create_group

    tank = make_hero(db, PLAYER, "TanqueWeb", "bastion")
    healer = make_hero(db, OTHER, "SanadoraWeb", "luminar")
    damage = [
        make_hero(db, 444000444 + index, f"DpsWeb{index}", "arcanista")
        for index in range(3)
    ]
    party = [tank, healer, *damage]
    for character_id in party:
        _set_level(db, character_id, 5)
    group_id = create_group(db, tank)
    with db.connection() as conn:
        conn.execute(
            "UPDATE game_group_members SET role='tank' WHERE group_id=? AND character_id=?",
            (group_id, tank),
        )
        conn.execute(
            "INSERT INTO game_group_members(group_id,character_id,role) VALUES(?,?,'healer')",
            (group_id, healer),
        )
        for character_id in damage:
            conn.execute(
                "INSERT INTO game_group_members(group_id,character_id,role) VALUES(?,?,'damage')",
                (group_id, character_id),
            )

    result = svc.run_dungeon(db, PLAYER, tank, "camera_cartografica", "normal")
    assert result["run_id"] > 0 and result["encounters"]
    assert result["party_roles"] == {"tank": 1, "healer": 1, "damage": 3, "support": 0}
    assert next(row for row in result["rewards"] if row["mine"])["name"] == "TanqueWeb"
    with pytest.raises(svc.ServiceError):
        svc.run_dungeon(db, PLAYER, tank, "camera_cartografica", "normal")


def test_dungeon_locked_below_level(db):
    hero = make_hero(db)
    with pytest.raises(svc.ServiceError):
        svc.run_dungeon(db, PLAYER, hero, "camera_cartografica", "normal")


def test_friends_group_and_guild_flow(db):
    hero = make_hero(db)
    other = make_hero(db, OTHER, "AmigoWeb")
    # Amistad por username, sin exponer IDs de Telegram.
    sent = svc.friend_request(db, PLAYER, f"user{OTHER}")
    assert sent["message"] == "Solicitud enviada."
    view = svc.friends_view(db, OTHER)
    assert view["requests"][0]["username"] == f"user{PLAYER}"
    assert view["requests"][0]["character_name"] == "HeroeWeb"
    assert view["requests"][0]["display_name"] == "HeroeWeb"
    assert view["requests"][0]["identifier"] == "HeroeWeb"
    assert "telegram_id" not in str(view)
    svc.friend_accept(db, OTHER, "HeroeWeb")
    assert svc.friends_view(db, PLAYER)["friends"][0]["display_name"] == "AmigoWeb"
    assert svc.friends_view(db, PLAYER)["referral_code"]
    # Grupo: crear, invitar, aceptar, rol y chat.
    svc.group_create(db, PLAYER, hero)
    svc.group_invite(db, PLAYER, hero, f"user{OTHER}")
    invites = svc.group_view(db, OTHER, other)["invites"]
    assert invites and invites[0]["leader_name"] == "HeroeWeb"
    joined = svc.group_accept(db, OTHER, other, invites[0]["group_id"])
    assert len(joined["group"]["members"]) == 2
    svc.group_role(db, OTHER, other, "tank")
    chat = svc.group_chat(db, OTHER, other, "Hola grupo")
    assert chat["messages"][-1]["message"] == "Hola grupo"
    # Gremio: crear, unirse desde públicos, chat y salir.
    svc.guild_create(db, PLAYER, hero, "Gremio Web")
    public = svc.guild_view(db, OTHER, other)["public_guilds"]
    assert public and public[0]["name"] == "Gremio Web"
    svc.guild_join(db, OTHER, other, public[0]["id"])
    guild = svc.guild_view(db, PLAYER, hero)["guild"]
    assert len(guild["members"]) == 2
    assert "telegram_id" not in str(guild)
    svc.guild_member_role(db, PLAYER, hero, other, "officer")
    svc.guild_chat(db, OTHER, other, "Hola gremio")
    assert svc.guild_leave(db, OTHER, other)["message"]
    with pytest.raises(svc.ServiceError):
        svc.guild_create(db, PLAYER, hero, "ANK Supremo")


def test_events_join_and_admin_only_create(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    hero = make_hero(db)
    make_hero(db, OWNER, "NandoWeb")
    with pytest.raises(svc.ServiceError) as exc:
        svc.event_create(db, PLAYER, "Torneo", "", "2027-01-01T20:00:00-05:00",
                         1, 40, 50)
    assert exc.value.status == 403
    created = svc.event_create(db, OWNER, "Torneo de prueba", "Venid",
                               "2027-01-01T20:00:00-05:00", 1, 40, 50)
    events = svc.events_view(db, PLAYER, hero)["events"]
    assert events and events[0]["id"] == created["event_id"]
    svc.event_join(db, PLAYER, hero, created["event_id"])
    assert svc.events_view(db, PLAYER, hero)["events"][0]["joined"]
    with pytest.raises(svc.ServiceError):
        svc.event_join(db, PLAYER, hero, created["event_id"])


def test_admin_panel_permissions_and_actions(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    hero = make_hero(db)
    make_hero(db, OWNER, "NandoWeb")
    with pytest.raises(svc.ServiceError) as exc:
        svc.admin_view(db, PLAYER)
    assert exc.value.status == 403
    view = svc.admin_view(db, OWNER)
    assert view["rank"] == "owner" and len(view["accounts"]) == 2
    gold_before = svc.character_detail(db, PLAYER, hero)["gold"]
    svc.admin_adjust_gold(db, OWNER, hero, 500, "recompensa web",
                          "web-test-gold-1")
    # Misma clave de idempotencia: no se paga dos veces.
    svc.admin_adjust_gold(db, OWNER, hero, 500, "recompensa web",
                          "web-test-gold-1")
    assert svc.character_detail(db, PLAYER, hero)["gold"] == gold_before + 500
    svc.admin_grant_xp(db, OWNER, hero, 100, "xp web", "web-test-xp-1")
    svc.admin_set_rank(db, OWNER, PLAYER, "moderador", "ayuda",
                       "web-test-rank-1")
    assert svc.account_state(db, PLAYER)["rank"] == "moderador"
    # Un moderador ve y suspende, pero no toca economía ni rangos.
    assert svc.admin_view(db, PLAYER)["rank"] == "moderador"
    with pytest.raises(svc.ServiceError):
        svc.admin_adjust_gold(db, PLAYER, hero, 10, "x", "web-test-gold-2")
    with pytest.raises(svc.ServiceError):
        svc.admin_set_rank(db, PLAYER, OTHER, "admin", "x", "web-test-rank-2")
    # Suspender desde la web revoca también las sesiones web.
    code = create_link_code(db, OTHER)
    make_hero(db, OTHER, "OtroWeb")
    session = redeem_link_code(db, create_link_code(db, OTHER))
    assert session and session_account(db, session["token"]) == OTHER
    svc.admin_set_suspension(db, OWNER, OTHER, True, "prueba web",
                             "web-test-suspend-1")
    assert session_account(db, session["token"]) is None
