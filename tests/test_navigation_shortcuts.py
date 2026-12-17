"""Navegación y atajos (orden del propietario, 2026-12-16).

Barra inferior por frecuencia con Explorar en el centro, panel «Hoy» y
atajos en Inicio, accesos agrupados, insignias de aviso y Más agrupado.
Comprobaciones estáticas sobre la cáscara servida, como las visuales.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
APP_CSS = (ROOT / "web_static" / "app.css").read_text(encoding="utf-8")
INDEX = (ROOT / "web_static" / "index.html").read_text(encoding="utf-8")
SW = (ROOT / "web_static" / "sw.js").read_text(encoding="utf-8")


def test_bottom_nav_order_and_badges():
    order = [INDEX.index(f'data-route="{r}"') for r in
             ("inicio", "misiones", "explorar", "mochila", "mas")]
    assert order == sorted(order)
    assert 'class="nav-main"' in INDEX
    assert 'data-badge="misiones"' in INDEX
    assert 'data-badge="mas"' in INDEX


def test_badges_refresh_from_pages():
    for key in ("misiones", "amigos", "eventos", "grupo", "gremio"):
        assert f'setBadge("{key}"' in APP_JS
    assert "renderBadges" in APP_JS
    assert "game_ank_badges" in APP_JS


def test_inicio_today_panel_and_shortcuts():
    assert "Hoy" in APP_JS and "today-card" in APP_JS
    assert "shortcut-row" in APP_JS
    for title in ("Combatir", "Diario", "Mazmorra", "Mercado"):
        assert title in APP_JS
    for group in ("Jugar", "Tu héroe", "Comunidad"):
        assert group in APP_JS


def test_mas_grouped_with_svg_icons():
    for group in ("Aventura", "Comunidad", "Tu cuenta"):
        assert group in APP_JS
    mas = APP_JS[APP_JS.index("async function pageMas"):]
    mas = mas[:mas.index("window.logout")]
    assert "🏰" not in mas and "🏪" not in mas


def test_medium_polish_fitting_reorganization():
    assert "skeleton" in APP_JS and ".sk-card" in APP_CSS
    assert "emptyState" in APP_JS
    assert "togglePassword" in APP_JS and "wirePasswordHint" in APP_JS
    assert "copyReferral" in APP_JS
    # El bloque Propietario no se muestra a cuentas con rango.
    assert "account.rank ? \"\"" in APP_JS
    assert "game-ank-shell-v12" in SW


def test_bottom_nav_hidden_in_creation_and_character_selection():
    # La barra inferior no aparece creando personaje ni en la
    # selección de personajes (orden del propietario, 2026-12-17).
    assert "#bottomnav[hidden]{display:none!important}" in APP_CSS
    assert '"personajes"]' in APP_JS
    assert "pagePersonajes" in APP_JS
