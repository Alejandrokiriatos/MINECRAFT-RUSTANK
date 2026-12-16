"""Paginación completa de la app: inicio, registro y creación por páginas.

Cada paso tiene su página (bienvenida → entrar/registro → facción →
raza con historia → clase con explicación → nombre/resumen) y el
servidor sigue validando compatibilidad y la reserva ANK.
"""
import asyncio
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

import game_service as svc
from database import GameDatabase
from game_data import CLASSES, FACTIONS, RACES, is_class_compatible
from web_app import register_web_routes
from web_auth import create_link_code

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")

OWNER = 111_000_111
PLAYER = 222_000_222


@pytest.fixture()
def db(tmp_path):
    database = GameDatabase(tmp_path / "pages.sqlite3")
    database.initialize()
    return database


# --- Catálogo con historia y explicaciones ---------------------------------

def test_catalog_has_story_for_every_faction_race_and_class():
    catalog = svc.creation_catalog()
    assert {f["id"] for f in catalog["factions"]} == set(FACTIONS)
    for faction in catalog["factions"]:
        assert len(faction["story"]) > 200
        assert faction["path"]
    races = [race for race_list in catalog["races"].values()
             for race in race_list]
    assert len(races) == 14
    for race in races:
        assert len(race["history"]) > 300, race["id"]
        assert race["talent"] and len(race["compatible_classes"]) == 5
    assert len(catalog["classes"]) == 10
    for cls in catalog["classes"]:
        assert len(cls["explanation"]) > 150, cls["id"]
        assert cls["playstyle"] and cls["group_role"] and cls["role"]


def test_catalog_does_not_mutate_game_data():
    svc.creation_catalog()
    assert all("history" not in race
               for race_list in RACES.values() for race in race_list)
    assert all("explanation" not in cls for cls in CLASSES)


# --- Páginas servidas por la app --------------------------------------------

def test_app_has_own_page_for_each_step():
    for route in ("bienvenida", "entrar", "registro", "verificar",
                  "recuperar", "crear", "crear/raza", "crear/clase",
                  "crear/nombre"):
        assert f'"{route}"' in APP_JS, route
    for marker in ("pageBienvenida", "pageEntrar", "pageRegistro",
                   "Paso ${step} de 4", "pickFaction", "pickRace",
                   "pickClass", "sessionStorage"):
        assert marker in APP_JS, marker
    # Sin vía de código del bot en la app.
    assert "Código del bot" not in APP_JS
    assert "/api/auth/link" not in APP_JS


def test_creation_pages_show_history_and_explanation():
    assert "r.history" in APP_JS and "r.talent" in APP_JS
    assert "c.explanation" in APP_JS and "c.playstyle" in APP_JS
    assert "c.group_role" in APP_JS
    assert "f.story" in APP_JS and "f.motto" in APP_JS


# --- Validación en servidor --------------------------------------------------

def test_create_rejects_incompatible_race_class_and_faction(db):
    db.upsert_user(PLAYER, "p", "P")
    # Auralis (Pacto) no puede ser Sepulcral.
    assert not is_class_compatible("pacto", "auralis", "sepulcral")
    with pytest.raises(svc.ServiceError):
        svc.create_character(db, PLAYER, "Incompatible", "pacto",
                             "auralis", "sepulcral")
    # Una raza de la Legión no vale con facción Pacto.
    with pytest.raises(svc.ServiceError):
        svc.create_character(db, PLAYER, "Cruzado", "pacto",
                             "varkh", "bastion")
    assert db.list_characters(PLAYER) == []


def test_create_reserved_ank_only_for_owner(db, monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", str(OWNER))
    db.upsert_user(PLAYER, "p", "P")
    with pytest.raises(svc.ServiceError, match="ANK"):
        svc.create_character(db, PLAYER, "Lord ANK", "legion",
                             "varkh", "duelista")
    # Frank no se bloquea: ANK dentro de otra palabra no es la palabra ANK.
    created = svc.create_character(db, PLAYER, "Frank", "legion",
                                   "varkh", "duelista")
    assert created["name"] == "Frank"
    db.upsert_user(OWNER, "nando", "Nando")
    owner_char = svc.create_character(db, OWNER, "ANK", "legion",
                                      "varkh", "bastion")
    assert owner_char["name"] == "ANK"


def test_http_creation_catalog_and_create_flow(db):
    db.upsert_user(PLAYER, "p", "P")
    code = create_link_code(db, PLAYER)

    async def scenario(client):
        shell = await client.get("/app")
        assert shell.status == 200
        js = await client.get("/app/app.js")
        assert js.status == 200
        assert "pageBienvenida" in await js.text()
        ok = await client.post("/api/auth/link", json={"code": code})
        assert ok.status == 200
        client.session.cookie_jar.update_cookies(
            {"game_ank_session": ok.cookies["game_ank_session"].value})
        catalog = await client.get("/api/catalog/creation")
        assert catalog.status == 200
        data = await catalog.json()
        assert len(data["factions"]) == 2
        assert all(r["history"] for races in data["races"].values()
                   for r in races)
        assert all(c["explanation"] for c in data["classes"])
        headers = {"X-Game-Ank": "1"}
        bad = await client.post("/api/characters", headers=headers, json={
            "name": "Incompatible", "faction_id": "pacto",
            "race_id": "auralis", "class_id": "sepulcral"})
        assert bad.status == 400
        created = await client.post("/api/characters", headers=headers, json={
            "name": "HeroePaginas", "faction_id": "pacto",
            "race_id": "silvar", "class_id": "guardaverde"})
        assert created.status == 200
        assert (await created.json())["name"] == "HeroePaginas"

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
