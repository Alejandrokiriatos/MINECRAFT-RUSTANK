from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_friend_list_forces_fresh_server_state_and_refreshes_on_return():
    app = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
    assert 'cache: "no-store"' in app
    assert "window.friendRefresh" in app
    assert 'document.addEventListener("visibilitychange"' in app
    assert 'location.hash.includes("amigos")' in app
    assert 'onclick="friendRefresh()"' in app
