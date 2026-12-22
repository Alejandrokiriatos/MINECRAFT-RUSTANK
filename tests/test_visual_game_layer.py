"""Capa visual de juego: HUD con retrato y barras, ficha de héroe, rangos de
enemigo y recolección con cargas, enfriamiento visible y cuenta atrás."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
APP_CSS = (ROOT / "web_static" / "app.css").read_text(encoding="utf-8")
SW = (ROOT / "web_static" / "sw.js").read_text(encoding="utf-8")
PROF = (ROOT / "profession_system.py").read_text(encoding="utf-8")


def test_header_hud_shows_avatar_name_level_bars_and_gold():
    assert "function hudHtml(c)" in APP_JS
    assert "function syncChrome(routeName)" in APP_JS
    assert 'class="hud-avatar"' in APP_JS
    assert 'class="hud-bar hp"' in APP_JS
    assert 'class="hud-bar xp"' in APP_JS
    assert 'class="hud-gold"' in APP_JS
    assert "hudHtml(c)" in APP_JS
    assert "c.class_art" in APP_JS and "c.xp_next" in APP_JS
    for selector in ("button.hud{", ".hud-avatar{", ".hud-bar.hp>i",
                     ".hud-bar.xp>i", ".hud-gold{"):
        assert selector in APP_CSS, f"Falta estilo del HUD: {selector}"


def test_home_hero_card_is_a_game_sheet():
    assert 'class="card hero-card hero-stage"' in APP_JS
    assert 'class="level-orb"' in APP_JS
    assert 'class="vitals"' in APP_JS
    assert 'class="stat-tiles"' in APP_JS
    assert 'class="stat-tile"' in APP_JS
    # Se conserva el retrato con arte de clase y el nombre del héroe.
    assert "portrait(detail.class_art" in APP_JS
    assert "hero-card" in APP_JS
    assert ".hero-card.hero-stage{" in APP_CSS
    assert ".hero-stage .level-orb{" in APP_CSS
    assert ".hero-stage .stat-tiles{" in APP_CSS


def test_enemy_cards_show_rank_and_are_styled_by_tier():
    assert 'class="card enemy-card rank-${esc(e.rank || "normal")}"' in APP_JS
    assert 'class="chip rank-chip"' in APP_JS
    for selector in (".enemy-card.rank-normal{", ".enemy-card.rank-elite{",
                     ".enemy-card.rank-boss{"):
        assert selector in APP_CSS, f"Falta estilo de rango: {selector}"


def test_gather_nodes_show_charge_pips_and_live_cooldowns():
    assert '"cooldown_left": wait_left' in PROF
    assert '"ready": available and wait_left <= 0' in PROF
    assert '"gather_cooldown": GATHER_COOLDOWN_SECONDS' in PROF
    assert '"skin_cooldown_left": _cooldown_left(desuello_row, now)' in PROF
    assert "def _cooldown_left(row: Any, now: float) -> int" in PROF
    assert "charge-pips" in APP_JS
    assert "data-gather-status" in APP_JS
    assert 'data-wait-kind="cooldown"' in APP_JS
    assert 'data-wait-kind="respawn"' in APP_JS
    assert 'data-wait-kind="skin"' in APP_JS
    assert "function gameClock(seconds)" in APP_JS
    assert "function startGatherTicker()" in APP_JS
    assert "function stopGatherTicker()" in APP_JS
    assert "function tickGatherTimers()" in APP_JS
    assert "startGatherTicker();" in APP_JS
    # El ticker se detiene al cambiar de pantalla y al cargar/caer una vista.
    assert "function route()" in APP_JS
    route_block = APP_JS.split("window.route = async function route()", 1)[1] \
        .split("const NOTICE_MESSAGES", 1)[0]
    assert "stopGatherTicker();" in route_block
    assert "stopGatherTicker();" in APP_JS.split("function loading", 1)[1].split("}", 1)[0]
    assert "function skinActionHtml(data)" in APP_JS
    assert "entrega al menos un material" in APP_JS
    for selector in (".gather-node-card.is-ready{", ".charge-pips i.on{",
                     ".charge-line{", ".skin-card{"):
        assert selector in APP_CSS, f"Falta estilo de recolección: {selector}"


def test_visual_game_layer_keeps_medieval_palette_and_motion_preferences():
    for color in ("#dfc17e", "#151b24", "#222e39"):
        assert color in APP_CSS
    assert "prefers-reduced-motion:reduce" in APP_CSS
    assert "game-ank-shell-v19" in SW
