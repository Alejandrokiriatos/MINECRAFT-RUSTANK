from __future__ import annotations

from community_systems import accept_friend, list_friends, request_friend
from database import GameDatabase


def test_accepted_friend_appears_in_both_players_friend_lists(tmp_path):
    db = GameDatabase(tmp_path / "friends.sqlite3")
    db.initialize()
    with db.connection() as conn:
        conn.executemany(
            "INSERT INTO users(telegram_id,username,first_name) VALUES(?,?,?)",
            [
                (101, "player_one", "Jugador Uno"),
                (202, "player_two", "Jugador Dos"),
            ],
        )

    assert request_friend(db, 101, "player_two") == "sent"
    assert accept_friend(db, 202, 101) is True

    one_friends = list_friends(db, 101)
    two_friends = list_friends(db, 202)
    assert [int(friend["telegram_id"]) for friend in one_friends] == [202]
    assert [int(friend["telegram_id"]) for friend in two_friends] == [101]
