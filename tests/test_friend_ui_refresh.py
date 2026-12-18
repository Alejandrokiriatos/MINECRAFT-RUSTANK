from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")


def test_friend_list_refreshes_after_remote_acceptance_without_reopening_page():
    assert 'api("/api/friends?refresh=" + Date.now())' in APP_JS
    assert "friendsPollTimer" in APP_JS
    assert "pageAmigos(true)" in APP_JS
    assert 'window.friendsRefresh = () => pageAmigos(true)' in APP_JS
    assert 'cache: "no-store"' in APP_JS


def test_friend_page_polling_only_runs_while_visible_on_friends_list():
    assert 'document.visibilityState === "visible"' in APP_JS
    assert 'document.body.dataset.page === "amigos"' in APP_JS
    assert 'window.friendsTab !== "search"' in APP_JS


def test_dungeon_ui_explains_five_player_role_requirements():
    assert "exactamente 5 jugadores" in APP_JS
    assert "1 Tanque y 1 Sanador obligatorios" in APP_JS
    assert "3 DPS" in APP_JS
    assert "Mazmorras por nivel (1–40)" in APP_JS
    assert "Jefes de mundo" in APP_JS


def test_group_invites_use_character_identifier_when_username_is_missing():
    assert "data.friends.filter(f => f.identifier)" in APP_JS
    assert "groupInvite('${esc(f.identifier)}')" in APP_JS
