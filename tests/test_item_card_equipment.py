"""Ficha de objeto desplegable y página Mi equipo con retrato de clase."""
import base64
from pathlib import Path

import pytest

import game_service as svc
from art_data import CLASS_ART, class_art
from database import GameDatabase
from game_data import CLASSES

BASE = Path(__file__).resolve().parent.parent
PLAYER = 444_000_444


@pytest.fixture()
def db(tmp_path):
    database = GameDatabase(tmp_path / "items.sqlite3")
    database.initialize()
    return database


def test_item_view_has_full_card_fields():
    view = svc.item_view("aster_blade", 2, {"weapon": "rusty_sword"})
    assert view["name"] == "Filo de Aster"
    assert view["rarity"] == "rare" and view["rarity_name"] == "Raro"
    assert view["slot_name"] == "Arma" and view["kind_name"] == "Arma"
    assert view["attack"] == 9 and view["defense"] == 1
    assert view["level"] == 8 and view["price"] == 90
    assert view["quantity"] == 2
    assert view["description"]  # historia de la ficha
    assert view["equipped_name"] == "Espada de guardia gastada"
    assert view["attack_change"] == 7 and view["defense_change"] == 1


def test_every_class_has_light_white_portrait_asset():
    assert {c["id"] for c in CLASSES} == set(CLASS_ART)
    for class_id, url in CLASS_ART.items():
        assert url == f"/app/assets/classes/{class_id}.webp"
        encoded = BASE / "assets" / "classes" / f"{class_id}.webp.b64"
        raw = base64.b64decode(encoded.read_text())
        assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
        assert len(raw) < 120_000  # ligero para la conexión en Cuba
    assert class_art("bastion").endswith("bastion.webp")
    assert class_art("no-existe") is None


def test_character_and_creation_catalog_expose_class_art(db):
    db.upsert_user(PLAYER, "jugador", "Jugador")
    character_id = db.create_character(
        PLAYER, "HeroeEquipo", "pacto", "auralis", "bastion")
    detail = svc.character_detail(db, PLAYER, character_id)
    assert detail["class_art"] == "/app/assets/classes/bastion.webp"
    assert detail["equipment"]  # ranuras para Mi equipo
    catalog = svc.creation_catalog()
    assert all(cls["art"] for cls in catalog["classes"])


def test_app_shell_has_item_sheet_and_equipment_page():
    js = (BASE / "web_static" / "app.js").read_text()
    html = (BASE / "web_static" / "index.html").read_text()
    css = (BASE / "web_static" / "app.css").read_text()
    assert 'id="sheet"' in html and "closeSheet" in js
    assert "openItemSheet" in js and "Nivel requerido" in js
    assert "pageEquipo" in js and '"equipo": pageEquipo' in js
    assert "LEFT_SLOTS" in js and "RIGHT_SLOTS" in js
    assert "portrait(detail.class_art" in js and ".equip-stage" in css
    # La ficha se usa en mochila, banco, mercado y equipo puesto.
    assert js.count("itemRow(") >= 3
