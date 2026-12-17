"""Mejoras visuales de prioridad alta (planilla aprobada 2026-12-16).

Bloque 1: barra inferior, iconos SVG propios, retratos sin fondo blanco,
cabecera sincronizada, portada con arte y creación compacta.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
APP_CSS = (ROOT / "web_static" / "app.css").read_text(encoding="utf-8")
INDEX = (ROOT / "web_static" / "index.html").read_text(encoding="utf-8")
SW_JS = (ROOT / "web_static" / "sw.js").read_text(encoding="utf-8")


def test_bottom_nav_aligned_and_hidden_before_character():
    assert "max-width:640px" in APP_CSS.split("#bottomnav{")[1].split("}")[0]
    assert "NO_NAV_ROUTES" in APP_JS
    for route in ("bienvenida", "entrar", "registro", "crear"):
        assert f'"{route}"' in APP_JS
    assert "nav.hidden = !c || NO_NAV_ROUTES.includes(routeName)" in APP_JS


def test_own_svg_icon_set_no_emoji_nav():
    assert "const ICON_PATHS" in APP_JS
    assert "function icon(name" in APP_JS
    for name in ("home", "bag", "swords", "scroll", "menu"):
        assert f'data-icon="{name}"' in INDEX
    assert "🎒" not in INDEX and "🏠" not in INDEX


def test_race_class_faction_icons_mapped_by_id():
    for race in ("auralis", "brumarios", "umbrios", "kharvek"):
        assert race in APP_JS.split("RACE_ICONS")[1].split("}")[0]
    assert "function raceIcon(id)" in APP_JS
    assert "function classIcon(id)" in APP_JS
    assert "function factionIcon(id)" in APP_JS


def test_portraits_dark_gradient_reserved_space():
    assert "function portrait(src" in APP_JS
    assert "aspect-ratio:3/4" in APP_CSS
    assert "mix-blend-mode:multiply" in APP_CSS
    # El fondo blanco pelado ya no se usa en retratos de clase.
    assert ".class-art" not in APP_JS


def test_header_single_source_of_state():
    assert "function updateCharacterState(patch" in APP_JS


def test_landing_hero_art_and_faction_colors():
    assert "chamber_sentinel.webp" in APP_CSS
    assert "faction-pacto" in APP_JS and "faction-legion" in APP_JS
    assert ".faction-pacto{" in APP_CSS and ".faction-legion{" in APP_CSS
    # Sin logo duplicado gigante de emoji en la portada.
    assert "hero-icon" not in APP_JS


def test_creation_compact_with_read_more_and_sticky_continue():
    assert "Leer su historia" in APP_JS
    assert "race-grid" in APP_JS and "race-card" in APP_JS
    assert "classProfile" in APP_JS and "statbar" in APP_CSS
    assert APP_JS.count("sticky-actions") >= 3
    assert "event.stopPropagation()" in APP_JS


def test_cache_renewed():
    version = int(re.search(r"game-ank-shell-v(\d+)", SW_JS).group(1))
    assert version >= 6


def test_character_home_portrait_xp_and_grid():
    assert "hero-card" in APP_JS
    assert "portrait(detail.class_art" in APP_JS
    assert "access-grid" in APP_JS  # accesos agrupados sin huecos
    # Habilidades sin duplicar la técnica básica.
    assert "a.id !== detail.skill.id" in APP_JS
    assert "a.id !== battle.skill.id" in APP_JS


def test_backpack_icons_filters_counter_and_bank():
    assert "itemIcon(item)" in APP_JS
    assert "setMochilaFilter" in APP_JS
    for kind in ("weapon", "armor", "accessory"):
        assert f'"{kind}"' in APP_JS
    assert "objetos</b>" in APP_JS
    assert "El banco guarda objetos a salvo" in APP_JS
    assert "rarity_icon" not in APP_JS


def test_explore_rewards_and_combat_versus():
    assert "zone-head" in APP_JS and "enemyThumb" in APP_JS
    assert "xp_reward" in APP_JS and "gold_reward" in APP_JS
    assert "versus" in APP_JS and "float-dmg" in APP_CSS
    assert "battle-history" in APP_JS and "ability-grid" in APP_JS
    # La cabecera se sincroniza con la salud real del combate.
    assert "hp: battle.player_hp" in APP_JS


def test_enemy_view_exposes_rewards():
    service = (ROOT / "game_service.py").read_text(encoding="utf-8")
    assert '"xp_reward": int(enemy.get("xp", 0))' in service
    assert '"gold_reward": int(enemy.get("gold", 0))' in service
