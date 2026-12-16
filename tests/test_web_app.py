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


def make_hero(db, telegram_id=PLAYER, name="HeroeWeb"):
    db.upsert_user(telegram_id, f"user{telegram_id}", "Jugador")
    return db.create_character(telegram_id, name, "pacto", "auralis", "bastion")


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
