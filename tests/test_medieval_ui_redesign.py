"""Regressions del rediseño medieval (PWA visual, sin lógica de juego).

Estas pruebas verifican que la nueva familia de iconos, tema, manifiesto
y clases por pantalla se mantengan consistentes durante el trabajo visual.
"""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
APP_CSS = (ROOT / "web_static" / "app.css").read_text(encoding="utf-8")
INDEX = (ROOT / "web_static" / "index.html").read_text(encoding="utf-8")
SW = (ROOT / "web_static" / "sw.js").read_text(encoding="utf-8")
WEB_APP = (ROOT / "web_app.py").read_text(encoding="utf-8")
GAME_SERVICE = (ROOT / "game_service.py").read_text(encoding="utf-8")
MANIFEST = json.loads(
    (ROOT / "web_static" / "manifest.webmanifest").read_text(encoding="utf-8")
)
ICON = (ROOT / "web_static" / "icon.svg").read_text(encoding="utf-8")


def _icon_names():
    block = APP_JS.split("const ICON_PATHS = {", 1)[1].split("\n};", 1)[0]
    return set(re.findall(r"^\s*([A-Za-z_]\w*):", block, re.M))


def test_all_direct_svg_icon_calls_have_a_path():
    calls = set(re.findall(r"icon\((?:'|\x22)([A-Za-z_]\w*)(?:'|\x22)", APP_JS))
    missing = calls - _icon_names()
    assert not missing, f"Iconos SVG sin definir: {sorted(missing)}"


def test_headings_use_a_shared_screen_title_and_no_emoji_heading_icons():
    headings = re.findall(r"<h[123]\b[^>]*>[\s\S]*?</h[123]>", APP_JS)
    emoji_heading = [
        heading for heading in headings
        if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", heading)
    ]
    assert not emoji_heading, f"Encabezados con emoji mezclado: {emoji_heading}"
    assert "screen-title" in APP_CSS
    assert APP_JS.count('class="screen-title"') >= 10


def test_pwa_theme_and_install_icon_match_the_medieval_palette():
    assert MANIFEST["theme_color"] == "#151b24"
    assert MANIFEST["background_color"] == "#151b24"
    assert 'content="#151b24"' in INDEX
    assert ICON.lstrip().startswith("<svg")
    assert "</svg>" in ICON
    assert "#dfc17e" in ICON


def test_service_worker_shell_uses_the_current_visual_cache():
    assert 'const CACHE = "game-ank-shell-v20"' in SW
    for asset in ("/app", "/app/app.css", "/app/app.js", "/app/icon.svg",
                  "/app/manifest.webmanifest"):
        assert asset in SW


def _luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.04045
        else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first, second):
    light, dark = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_core_text_and_controls_keep_readable_contrast():
    assert _contrast("#eee6d4", "#222e39") >= 4.5
    assert _contrast("#b9b19e", "#222e39") >= 4.5
    assert _contrast("#dfc17e", "#151b24") >= 4.5
    assert _contrast("#241b10", "#ead397") >= 4.5


def test_medieval_theme_and_phone_breakpoints_are_present():
    for color in ("#151b24", "#2a3945", "#b58c4b", "#dfc17e", "#e7d9b9"):
        assert color in APP_CSS
    assert "@media(max-width:430px)" in APP_CSS
    assert "@media(max-width:350px)" in APP_CSS
    assert "env(safe-area-inset-bottom)" in APP_CSS
    assert "prefers-reduced-motion:reduce" in APP_CSS


def test_page_specific_visual_sections_are_styled():
    for selector in (
        ".daily-contract-card", ".quest-card", ".npc-orders-card",
        ".guild-hall-card", ".guild-bank-card", ".friends-tabs",
        ".friend-request-card", ".chat-panel", ".equip-stage",
        ".enemy-card", ".today-card", ".guild-event-card", ".guild-ledger-card",
        ".group-role-card", ".dungeon-card", ".profession-card",
        ".gather-node-card", ".account-section", ".inn-card", ".character-card",
        ".faction-card", ".race-card", ".class-card", ".hero",
        ".friend-search-result-card", ".chat-message",
        ".home-hero", ".home-today", ".explore-zone", ".explore-enemies",
        ".explore-enemy-card", ".combat-arena", ".combat-controls"
    ):
        assert selector in APP_CSS, f"Falta tratamiento visual: {selector}"


def test_home_explore_and_battle_use_their_dedicated_visual_shells():
    for marker in (
        'class="card hero-card home-hero"',
        'class="card today-card home-today"',
        'class="zone-head explore-zone"',
        'class="explore-enemies"',
        'class="card enemy-card explore-enemy-card"',
        'class="card combat-arena"',
        'class="combat-actions combat-controls"',
    ):
        assert marker in APP_JS, f"Falta estructura de pantalla: {marker}"
    assert "@media (min-width:760px)" in APP_CSS
    assert "@media (max-width:430px)" in APP_CSS
    assert "@media (min-width:760px) and (orientation:landscape)" in APP_CSS


def test_chat_and_friend_search_have_dedicated_markup():
    assert 'class="chat-message"' in APP_JS
    assert 'class="chat-sender"' in APP_JS
    assert "friend-search-result-card" in APP_JS
    assert ".chat-message .chat-sender" in APP_CSS
    assert ".friend-search-result-card" in APP_CSS


def test_inventory_uses_type_specific_icons_and_only_real_stats():
    for kind, symbol in (
        ("weapon", 'item.kind === "weapon"'),
        ("armor", 'item.kind === "armor"'),
        ("accessory", 'item.kind === "accessory"'),
        ("material", 'item.kind === "material"'),
        ("consumable", 'item.kind === "consumable"'),
    ):
        assert symbol in APP_JS
        assert f".item-kind-{kind} .ic" in APP_CSS
    assert 'item.attack ?' in APP_JS and 'item.defense ?' in APP_JS
    assert 'const detail = [item.slot_name || kindLabel, level, stats]' in APP_JS


def test_router_only_adds_visual_page_metadata():
    assert 'document.body.dataset.page = (name || "inicio").replace(/\\//g, "-")' in APP_JS
    assert "view.dataset.page = document.body.dataset.page" in APP_JS
    # La navegación original y las rutas siguen definidas.
    for route in ('"inicio": pageInicio', '"explorar": pageExplorar',
                  '"mochila": pageMochila', '"gremio": pageGremio',
                  '"amigos": pageAmigos'):
        assert route in APP_JS



def test_base_palette_is_medieval_from_the_first_style_rule():
    root = re.search(r":root\s*\{([^}]*)\}", APP_CSS, re.S)
    assert root, "Falta la paleta base"
    variables = dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", root.group(1)))
    assert variables["bg"] == "#151b24"
    assert variables["card"] == "#222e39"
    assert variables["ink"] == "#eee6d4"
    assert variables["gold2"] == "#dfc17e"
    assert variables["parchment"] == "#e7d9b9"


def test_cover_art_is_packaged_and_served_by_the_existing_asset_route():
    asset = ROOT / "assets" / "bosses" / "chamber_sentinel.webp.b64"
    assert 'url("/app/assets/bosses/chamber_sentinel.webp")' in APP_CSS
    assert asset.is_file(), "Falta el arte de portada en Base64"
    encoded = re.sub(r"\s+", "", asset.read_text(encoding="ascii"))
    raw = base64.b64decode(encoded, validate=True)
    assert raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
    assert 'router.add_get("/app/assets/{path:.*}", app_asset)' in WEB_APP
    assert 'path.name + ".b64"' in WEB_APP


def test_inventory_row_uses_fields_returned_by_the_item_view():
    item_view = GAME_SERVICE.split("def item_view(", 1)[1].split(
        "\ndef equipment_view(", 1
    )[0]
    for field in ('"slot_name"', '"level"', '"attack"', '"defense"', '"kind"'):
        assert field in item_view
    assert 'item.kind === "weapon"' in APP_JS
    assert 'item.kind === "armor"' in APP_JS
    assert 'item.kind === "accessory"' in APP_JS
    assert 'item.kind === "material"' in APP_JS
    assert 'item.kind === "consumable"' in APP_JS
