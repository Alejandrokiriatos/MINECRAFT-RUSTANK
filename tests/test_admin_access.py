from admin_access import is_admin, parse_admin_ids


def test_parse_admin_ids_accepts_multiple_positive_numeric_ids():
    assert parse_admin_ids("1562745564, 12345,1562745564") == frozenset({1562745564, 12345})


def test_parse_admin_ids_ignores_empty_invalid_and_non_positive_values():
    assert parse_admin_ids(" , @nandos00, 0, -7, nope, 12abc ") == frozenset()


def test_is_admin_matches_exact_numeric_telegram_id(monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "1562745564, 777")
    assert is_admin(1562745564)
    assert is_admin(777)
    assert not is_admin(156274556)
    assert not is_admin(None)


def test_username_is_not_an_admin_credential(monkeypatch):
    monkeypatch.setenv("ADMIN_TELEGRAM_IDS", "@nandos00")
    assert not is_admin(1562745564)
