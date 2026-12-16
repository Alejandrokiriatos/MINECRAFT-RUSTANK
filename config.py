"""Configuración del bot. Los secretos se leen únicamente del entorno."""
from __future__ import annotations
import os
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    database_path: Path
    log_level: str
    github_token: str
    github_repo: str
    github_path: str
    github_branch: str
    sync_interval: int
    keepalive_interval: int
    telegram_enabled: bool = True

def load_settings() -> Settings:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    telegram_enabled = os.getenv(
        "GAME_ANK_TELEGRAM_DISABLED", "").strip().lower() not in (
            "1", "true", "yes", "si", "sí")
    token = os.getenv("BOT_TOKEN", "").strip()
    if telegram_enabled and not token:
        raise RuntimeError("Falta BOT_TOKEN. Configúralo como variable secreta en el hosting; no lo escribas en GitHub ni en el código.")
    data_dir = Path(os.getenv("DATA_DIR", "data")).expanduser()
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = Path(os.getenv("DATABASE_PATH", str(data_dir / "kame_ank.sqlite3"))).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return Settings(
        token,
        db_path,
        os.getenv("LOG_LEVEL", "INFO").upper(),
        os.getenv("GH_TOKEN", "").strip(),
        os.getenv("GH_DATA_REPO", "").strip(),
        os.getenv("GH_DATA_PATH", "kame_ank.sqlite3").strip(),
        os.getenv("GH_DATA_BRANCH", "main").strip() or "main",
        max(60, int(os.getenv("SYNC_INTERVAL_SECONDS", "300"))),
        max(60, int(os.getenv("KEEPALIVE_INTERVAL_SECONDS", "600"))),
        telegram_enabled,
    )
