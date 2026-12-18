from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HANDLERS = (ROOT / "handlers.py").read_text(encoding="utf-8")


def test_telegram_dungeon_menu_lists_world_bosses_and_five_player_requirements():
    assert "available_world_bosses" in HANDLERS
    assert "Grupo obligatorio de cinco" in HANDLERS
    assert "1 Tanque + 1 Sanador + 3 DPS recomendados" in HANDLERS
    assert "No puedes entrar en solitario" in HANDLERS


def test_telegram_never_creates_a_solo_group_to_start_dungeon():
    start = HANDLERS.split('async def dungeon_start_callback', 1)[1]
    start = start.split('@router.message(Command("reclamarmazmorra"))', 1)[0]
    assert "if not group:" in start
    assert "Crea un grupo e invita a cuatro jugadores" in start
    assert "len(member_ids) != 5" in start
    assert "analyze_party(group[\"members\"])" in start
    assert "create_group(db, character[\"id\"])" not in start


def test_telegram_confirmation_blocks_missing_roles_before_showing_start_button():
    confirm = HANDLERS.split('async def dungeon_confirm_callback', 1)[1]
    confirm = confirm.split('@router.callback_query(F.data.startswith("dungeon:start:"))', 1)[0]
    assert "ALL_DUNGEON_ACTIVITIES" in confirm
    assert "composition[\"ready\"]" in confirm
    assert "can_start" in confirm
