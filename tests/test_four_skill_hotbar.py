"""Regresión de la barra de cuatro habilidades por personaje."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
CSS = (ROOT / "web_static" / "app.css").read_text(encoding="utf-8")
SW = (ROOT / "web_static" / "sw.js").read_text(encoding="utf-8")


def test_combat_uses_four_configurable_skill_slots():
    assert 'slice(0, 4)' in APP
    assert 'game_ank_battle_loadout_' in APP
    assert 'window.openBattleLoadout' in APP
    assert 'window.toggleBattleSkill' in APP
    assert 'window.saveBattleLoadout' in APP
    assert 'Solo puedes preparar cuatro poderes.' in APP
    assert 'Ataque básico' in APP
    assert 'Defensa táctica' in APP
    assert 'combat-hotbar' in CSS


def test_skill_loadout_is_local_and_does_not_replace_server_validation():
    assert 'localStorage.setItem(window._battleLoadoutKey' in APP
    assert 'fightAction(\'attack\')' in APP
    assert 'fightAction(\'defend\')' in APP
    assert 'game-ank-shell-v19' in SW
