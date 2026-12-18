"""Sincronización de la base SQLite con un repositorio privado de GitHub.

Render no ofrece disco persistente en el plan gratuito: cada reinicio o
redeploy arranca con una instancia limpia. Para no perder el progreso, el bot
descarga la base al arrancar y publica una copia consistente cada cierto
intervalo mediante la API de contenidos de GitHub.

La base NO debe vivir en el repositorio del código: cada commit dispararía un
redeploy de Render (que a su vez borra el disco) y, si el repo es público, los
datos de los jugadores quedarían expuestos. Por eso se usa un repositorio
privado aparte, configurado con ``GH_DATA_REPO``.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import logging
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import aiohttp

API_BASE = "https://api.github.com"
logger = logging.getLogger(__name__)

# Las bases antiguas pueden carecer de tablas añadidas por expansiones
# anteriores; se aceptan para que GameDatabase.initialize las migre.
LEGACY_REQUIRED_DB_TABLES = {"users", "characters", "character_stats"}

# Una base que ya tiene marcador de esquema debe conservar todas las tablas
# que almacenan progreso actual del jugador.
REQUIRED_DB_TABLES = {
    "users",
    "characters",
    "character_stats",
    "quest_progress",
    "inventory",
    "bank_storage",
    "equipment",
    "active_battles",
    "character_talents",
    "daily_quest_progress",
}
SCHEMA_META_TABLE = "schema_meta"
CURRENT_DB_SCHEMA_VERSION = 11

# Columnas mínimas del esquema histórico que GameDatabase puede migrar.
LEGACY_REQUIRED_COLUMNS = {
    "users": {
        "telegram_id", "username", "first_name", "created_at", "last_seen_at",
    },
    "characters": {
        "id", "telegram_id", "name", "faction_id", "race_id", "class_id",
        "level", "xp", "location_id", "created_at",
    },
    "character_stats": {"character_id", "hp", "max_hp", "attack", "defense"},
}

# Columnas que deben existir en el esquema v2 (progreso y regeneración).
SCHEMA_V2_REQUIRED_COLUMNS = {
    "users": {"telegram_id", "username", "first_name", "created_at", "last_seen_at"},
    "characters": {
        "id", "telegram_id", "name", "faction_id", "race_id", "class_id",
        "level", "xp", "gold", "location_id", "created_at",
    },
    "character_stats": {
        "character_id", "hp", "max_hp", "attack", "defense", "growth_level",
        "health_regen_at",
    },
    "quest_progress": {
        "character_id", "quest_id", "stage", "progress", "status",
        "started_at", "completed_at",
    },
    "inventory": {"character_id", "item_id", "quantity"},
    "bank_storage": {"character_id", "item_id", "quantity"},
    "equipment": {"character_id", "slot", "item_id"},
    "active_battles": {
        "character_id", "enemy_id", "enemy_hp", "player_hp", "round",
        "status", "started_at", "finished_at",
    },
    "character_talents": {
        "character_id", "branch_id", "talent_id", "rank", "updated_at",
    },
    "daily_quest_progress": {
        "character_id", "day_key", "quest_id", "enemy_id", "target_count",
        "progress", "status", "xp_reward", "gold_reward", "item_reward",
        "started_at", "claimed_at",
    },
    "schema_meta": {"key", "value"},
}

# Las copias v1 también deben conservar todas las tablas anteriores, salvo
# la marca de regeneración que se incorpora durante su migración.
SCHEMA_V1_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V2_REQUIRED_COLUMNS.items()
}
SCHEMA_V1_REQUIRED_COLUMNS["character_stats"].discard("health_regen_at")

# v3 añadió el historial de actividad. Se conserva su contrato para aceptar
# respaldos existentes y migrarlos aditivamente a v4.
SCHEMA_V3_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V2_REQUIRED_COLUMNS.items()
}
SCHEMA_V3_REQUIRED_COLUMNS["account_activity"] = {
    "id", "telegram_id", "character_id", "event_type", "entity",
    "details", "created_at",
}

# v4 añade comunidad, referidos, grupos, mazmorras y mercado.
SCHEMA_V4_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V3_REQUIRED_COLUMNS.items()
}
SCHEMA_V4_REQUIRED_COLUMNS.update({
    "friendships": {"user_low", "user_high", "requested_by", "status", "created_at", "updated_at"},
    "referral_codes": {"telegram_id", "code", "created_at"},
    "referrals": {"referred_telegram_id", "referrer_telegram_id", "status", "created_at", "rewarded_at"},
    "game_groups": {"id", "leader_character_id", "status", "created_at"},
    "game_group_members": {"group_id", "character_id", "role", "joined_at"},
    "game_group_invites": {"id", "group_id", "invited_telegram_id", "invited_by_character_id", "status", "created_at"},
    "market_listings": {"id", "seller_character_id", "item_id", "quantity", "price", "status", "created_at", "expires_at", "buyer_character_id", "completed_at"},
    "market_transactions": {"id", "listing_id", "buyer_character_id", "seller_character_id", "item_id", "quantity", "price", "fee", "created_at"},
    "dungeon_runs": {"id", "group_id", "dungeon_id", "difficulty", "status", "seed", "report_json", "reward_claimed", "started_at", "finished_at"},
    "dungeon_run_members": {"run_id", "character_id", "role", "result_hp", "xp_reward", "gold_reward", "item_reward", "claimed"},
})

# v5 incorpora gremios, invitaciones y chat persistente.
CURRENT_SCHEMA_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V4_REQUIRED_COLUMNS.items()
}
CURRENT_SCHEMA_REQUIRED_COLUMNS.update({
    "game_group_messages": {"id", "group_id", "sender_telegram_id", "sender_character_id", "message", "created_at"},
    "game_guilds": {"id", "name", "leader_character_id", "description", "status", "created_at"},
    "game_guild_members": {"guild_id", "character_id", "role", "joined_at"},
    "game_guild_invites": {"id", "guild_id", "invited_telegram_id", "invited_by_character_id", "status", "created_at"},
    "game_guild_messages": {"id", "guild_id", "sender_telegram_id", "sender_character_id", "message", "created_at"},
})

# v6 añade administración de cuentas/rangos y auditoría (tablas nuevas).
SCHEMA_V5_REQUIRED_COLUMNS = CURRENT_SCHEMA_REQUIRED_COLUMNS
SCHEMA_V6_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V5_REQUIRED_COLUMNS.items()
}
SCHEMA_V6_REQUIRED_COLUMNS.update({
    "account_admin_state": {
        "telegram_id", "rank", "suspended_at", "suspension_reason",
        "suspended_by", "updated_at", "updated_by",
    },
    "admin_audit_log": {
        "id", "idempotency_key", "actor_id", "target_telegram_id",
        "target_character_id", "action", "reason", "before_json",
        "after_json", "created_at",
    },
})

# v7 solo amplía el CHECK de rangos para admitir owner: mismas columnas
# que v6, así que un respaldo v6 se acepta y se migra al arrancar.
SCHEMA_V7_REQUIRED_COLUMNS = SCHEMA_V6_REQUIRED_COLUMNS

# v8 añade la identidad de la app web (tablas nuevas, aditivo).
SCHEMA_V8_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V7_REQUIRED_COLUMNS.items()
}
SCHEMA_V8_REQUIRED_COLUMNS.update({
    "web_link_codes": {"code_hash", "telegram_id", "expires_at", "used_at", "created_at"},
    "web_sessions": {"token_hash", "telegram_id", "expires_at", "created_at", "last_seen_at"},
})

# v9 añade credenciales de Gmail verificado y códigos de correo.
SCHEMA_V9_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V8_REQUIRED_COLUMNS.items()
}
SCHEMA_V9_REQUIRED_COLUMNS.update({
    "web_sessions": {"token_hash", "telegram_id", "expires_at", "created_at",
                     "last_seen_at", "user_agent"},
    "account_credentials": {
        "account_id", "email", "email_normalized", "password_hash",
        "email_verified_at", "pending_email", "pending_normalized",
        "failed_logins", "locked_until", "created_at", "updated_at",
    },
    "email_codes": {
        "id", "account_id", "purpose", "email_normalized", "code_hash",
        "expires_at", "attempts", "used_at", "created_at",
    },
})

# v10 añade profesiones, nodos, beneficios temporales y desuello pendiente.
SCHEMA_V10_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V9_REQUIRED_COLUMNS.items()
}
SCHEMA_V10_REQUIRED_COLUMNS.update({
    "character_professions": {
        "character_id", "profession_id", "skill", "cap", "tool_tier",
        "last_gather_at", "learned_at",
    },
    "profession_node_state": {"node_id", "charges", "respawn_at"},
    "character_buffs": {
        "character_id", "buff_key", "attack_bonus", "defense_bonus",
        "expires_at",
    },
    "character_skinning": {
        "character_id", "enemy_id", "region", "tier", "expires_at",
    },
})

# v11 añade el mercado NPC (pedidos y ventas) y gremios ampliados
# (nivel, banco, contribuciones y eventos de gremio).
SCHEMA_V11_REQUIRED_COLUMNS = {
    table: set(columns)
    for table, columns in SCHEMA_V10_REQUIRED_COLUMNS.items()
}
SCHEMA_V11_REQUIRED_COLUMNS.update({
    "game_guilds": {
        "id", "name", "leader_character_id", "description", "notice", "level",
        "xp", "bank_gold", "status", "created_at",
    },
    "market_npc_orders": {
        "id", "npc_id", "item_id", "quantity", "quantity_sold", "unit_price",
        "expires_at", "created_at",
    },
    "market_npc_sales": {
        "id", "character_id", "npc_id", "order_id", "item_id", "quantity",
        "unit_price", "total", "created_at",
    },
    "game_guild_contributions": {
        "id", "guild_id", "character_id", "kind", "amount", "item_id",
        "xp_gained", "created_at",
    },
    "game_guild_bank_items": {"guild_id", "item_id", "quantity"},
    "game_guild_bank_log": {
        "id", "guild_id", "character_id", "action", "kind", "item_id",
        "amount", "created_at",
    },
    "game_guild_events": {
        "id", "guild_id", "created_by_character_id", "title", "description",
        "goal_type", "goal_target", "goal_progress", "reward_gold",
        "reward_guild_xp", "status", "ends_at", "created_at", "completed_at",
    },
    "game_guild_event_participants": {
        "event_id", "character_id", "joined_at", "rewarded",
    },
})

SCHEMA_REQUIRED_COLUMNS_BY_VERSION = {
    1: SCHEMA_V1_REQUIRED_COLUMNS,
    2: SCHEMA_V2_REQUIRED_COLUMNS,
    3: SCHEMA_V3_REQUIRED_COLUMNS,
    4: SCHEMA_V4_REQUIRED_COLUMNS,
    5: SCHEMA_V5_REQUIRED_COLUMNS,
    6: SCHEMA_V6_REQUIRED_COLUMNS,
    7: SCHEMA_V7_REQUIRED_COLUMNS,
    8: SCHEMA_V8_REQUIRED_COLUMNS,
    9: SCHEMA_V9_REQUIRED_COLUMNS,
    10: SCHEMA_V10_REQUIRED_COLUMNS,
    CURRENT_DB_SCHEMA_VERSION: SCHEMA_V11_REQUIRED_COLUMNS,
}

def _is_valid_sqlite(path: Path) -> bool:
    """Comprueba integridad básica y tablas esenciales sin modificar la base."""
    if not path.is_file() or path.stat().st_size == 0:
        return False
    try:
        uri = path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as conn:
            result = conn.execute("PRAGMA quick_check").fetchone()
            if not result or result[0] != "ok":
                return False
            tables = {
                row[0] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if not LEGACY_REQUIRED_DB_TABLES.issubset(tables):
                return False

            if SCHEMA_META_TABLE not in tables:
                # Esquema antiguo: se comprueban las columnas mínimas que
                # permiten a initialize() ejecutar sus migraciones seguras.
                for table, required_columns in LEGACY_REQUIRED_COLUMNS.items():
                    actual_columns = {
                        row[1] for row in conn.execute(
                            f"PRAGMA table_info({table})"
                        ).fetchall()
                    }
                    if not required_columns.issubset(actual_columns):
                        return False
                return True

            version_row = conn.execute(
                "SELECT value FROM schema_meta WHERE key='schema_version'"
            ).fetchone()
            if not version_row:
                return False
            try:
                version = int(version_row[0])
            except (TypeError, ValueError):
                return False
            required_schema_columns = SCHEMA_REQUIRED_COLUMNS_BY_VERSION.get(version)
            if required_schema_columns is None:
                return False

            # Las versiones conocidas se validan de forma estricta. La versión
            # 1 se acepta solo para migrarla de forma segura a la versión actual.
            if not REQUIRED_DB_TABLES.issubset(tables):
                return False
            for table, required_columns in required_schema_columns.items():
                actual_columns = {
                    row[1] for row in conn.execute(
                        f"PRAGMA table_info({table})"
                    ).fetchall()
                }
                if not required_columns.issubset(actual_columns):
                    return False
            return True
    except (OSError, sqlite3.Error, ValueError):
        return False


def is_valid_sqlite_database(path: Path) -> bool:
    """Indica si existe una base local íntegra con las tablas esenciales del juego."""
    return _is_valid_sqlite(path)


def _is_valid_sqlite_bytes(data: bytes) -> bool:
    """Valida un respaldo descargado antes de permitir que reemplace un archivo."""
    if not data.startswith(b"SQLite format 3\x00"):
        return False
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "candidate.sqlite3"
        candidate.write_bytes(data)
        return _is_valid_sqlite(candidate)


def _preserve_invalid_file(destination: Path) -> None:
    """Aparta la base inválida y sus sidecars para que SQLite no mezcle WAL antiguo."""
    if destination.exists():
        invalid_copy = destination.with_name(destination.name + ".invalid")
        if invalid_copy.exists():
            digest = hashlib.sha256(destination.read_bytes()).hexdigest()[:8]
            invalid_copy = destination.with_name(
                destination.name + f".invalid.{digest}"
            )
        destination.replace(invalid_copy)
    else:
        invalid_copy = destination.with_name(destination.name + ".invalid")

    # El WAL puede contener transacciones confirmadas aún no volcadas: se conserva.
    wal = destination.with_name(destination.name + "-wal")
    if wal.exists():
        preserved_wal = invalid_copy.with_name(invalid_copy.name + "-wal")
        if preserved_wal.exists():
            digest = hashlib.sha256(wal.read_bytes()).hexdigest()[:8]
            preserved_wal = preserved_wal.with_name(
                preserved_wal.name + f".{digest}"
            )
        wal.replace(preserved_wal)

    # El SHM es solo memoria compartida/índice de coordinación, no contiene
    # transacciones confirmadas. SQLite puede modificarlo incluso al validar.
    shm = destination.with_name(destination.name + "-shm")
    shm.unlink(missing_ok=True)


class GitHubStoreError(RuntimeError):
    """Error irrecuperable al hablar con la API de GitHub."""


def snapshot_sqlite(source: Path) -> bytes:
    """Copia consistente de una base SQLite, incluyendo el WAL pendiente."""
    if not source.exists():
        return b""
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "snapshot.sqlite3"
        with closing(sqlite3.connect(source)) as origin, closing(
            sqlite3.connect(target)
        ) as copy:
            origin.backup(copy)
        return target.read_bytes()


class GitHubStore:
    """Lee y publica la base de datos en un repositorio privado de GitHub."""

    def __init__(
        self,
        token: str,
        repo: str,
        path: str,
        branch: str = "main",
    ) -> None:
        self.token = token
        self.repo = repo
        self.path = path
        self.branch = branch
        self._last_hash: str | None = None
        self._base_remote_sha: str | None = None
        self._baseline_ready = False
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    @property
    def enabled(self) -> bool:
        return bool(self.token and self.repo)

    @property
    def _contents_url(self) -> str:
        return f"{API_BASE}/repos/{self.repo}/contents/{self.path}"

    async def _download_blob(self, session: aiohttp.ClientSession, sha: str) -> bytes:
        """Descarga un blob por SHA para archivos que la Contents API no entrega."""
        url = f"{API_BASE}/repos/{self.repo}/git/blobs/{sha}"
        async with session.get(url) as response:
            if response.status != 200:
                raise GitHubStoreError(
                    f"descarga del blob falló: HTTP {response.status}"
                )
            payload = await response.json()
        if payload.get("encoding") != "base64":
            return b""
        try:
            return base64.b64decode(payload.get("content", ""))
        except (ValueError, TypeError):
            return b""

    async def pull(self, destination: Path) -> bool:
        """Restaura un respaldo o fija la versión remota de la que parte esta instancia.

        Si ya existe una base local válida, nunca se sustituye. Se compara con
        el respaldo remoto: si no coinciden, se bloquean las publicaciones
        automáticas hasta reconciliar ambas copias.
        """
        destination.parent.mkdir(parents=True, exist_ok=True)
        local_valid = _is_valid_sqlite(destination)
        local_snapshot = (
            await asyncio.to_thread(snapshot_sqlite, destination)
            if local_valid else b""
        )
        local_digest = hashlib.sha256(local_snapshot).hexdigest() if local_snapshot else ""

        async with aiohttp.ClientSession(headers=self._headers) as session:
            async with session.get(self._contents_url, params={"ref": self.branch}) as response:
                if response.status == 404:
                    logger.info("Sin base remota en %s; no hay respaldo que restaurar", self.path)
                    if local_valid:
                        marker = destination.with_name(destination.name + ".sync-conflict")
                        if marker.exists():
                            # La ausencia remota no resuelve un conflicto anterior:
                            # podría tratarse de un respaldo eliminado o de una ruta
                            # equivocada. Se conserva el bloqueo hasta reconciliación.
                            self._base_remote_sha = None
                            self._baseline_ready = False
                            self._last_hash = None
                            logger.error(
                                "No existe el respaldo remoto, pero permanece una marca "
                                "de conflicto previa. Se conserva el bloqueo manual."
                            )
                            return False
                        self._base_remote_sha = None
                        self._baseline_ready = True
                        self._last_hash = None
                    elif destination.exists():
                        _preserve_invalid_file(destination)
                    return False
                if response.status != 200:
                    raise GitHubStoreError(f"pull falló: HTTP {response.status}")
                payload = await response.json()

            remote_sha = payload.get("sha")
            encoded = payload.get("content", "")
            content = b""
            if encoded and payload.get("encoding", "base64") == "base64":
                try:
                    content = base64.b64decode(encoded)
                except (ValueError, TypeError):
                    content = b""

            # La Contents API devuelve contenido vacío para archivos de más de
            # 1 MB (encoding "none"). En ese caso se descarga el blob por SHA,
            # que admite hasta 100 MB, antes de validar e intentar restaurar.
            if not content and remote_sha and int(payload.get("size") or 0) > 0:
                content = await self._download_blob(session, remote_sha)

        if local_valid:
            marker = destination.with_name(destination.name + ".sync-conflict")
            if not remote_sha or not content or not _is_valid_sqlite_bytes(content):
                marker.write_text(
                    f"{local_digest}\n{remote_sha or ''}\nmanual\n",
                    encoding="utf-8",
                )
                self._base_remote_sha = None
                self._baseline_ready = False
                self._last_hash = None
                logger.error(
                    "La base local es válida, pero no se pudo validar el respaldo remoto. "
                    "Se conserva la base local y se bloquean las publicaciones automáticas."
                )
                return False

            remote_digest = hashlib.sha256(content).hexdigest()
            if local_digest != remote_digest:
                marker.write_text(
                    f"{local_digest}\n{remote_sha}\nmanual\n",
                    encoding="utf-8",
                )
                self._base_remote_sha = None
                self._baseline_ready = False
                self._last_hash = None
                logger.error(
                    "La base local y el respaldo remoto son distintos. No se reemplaza "
                    "ninguna copia y se bloquea la publicación hasta reconciliarlas."
                )
                return False

            marker.unlink(missing_ok=True)
            self._base_remote_sha = remote_sha
            self._baseline_ready = True
            self._last_hash = local_digest
            logger.info(
                "Base local y respaldo remoto coinciden; SHA de partida fijado (%s)",
                remote_sha,
            )
            return False

        if not content:
            raise GitHubStoreError(
                "GitHub devolvió el archivo sin contenido; no se reemplaza la base local"
            )
        if not content or not _is_valid_sqlite_bytes(content):
            raise GitHubStoreError(
                "El respaldo remoto no pasó la validación SQLite; se conserva el archivo local"
            )
        if not remote_sha:
            raise GitHubStoreError(
                "GitHub no devolvió el SHA del respaldo; no se puede fijar una versión segura"
            )

        temporary = destination.with_name(destination.name + ".restore.tmp")
        try:
            temporary.write_bytes(content)
            if not _is_valid_sqlite(temporary):
                raise GitHubStoreError(
                    "La copia temporal no superó la verificación SQLite"
                )
            if destination.exists():
                _preserve_invalid_file(destination)
            # Se reemplaza de forma atómica: nunca se deja un archivo a medio escribir.
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)

        self._base_remote_sha = remote_sha
        self._baseline_ready = True
        restored_snapshot = await asyncio.to_thread(snapshot_sqlite, destination)
        self._last_hash = hashlib.sha256(restored_snapshot).hexdigest()
        destination.with_name(destination.name + ".sync-conflict").unlink(
            missing_ok=True
        )
        logger.info("Base restaurada y validada desde GitHub (%s bytes)", len(content))
        return True

    async def _remote_sha(self, session: aiohttp.ClientSession) -> str | None:
        async with session.get(self._contents_url, params={"ref": self.branch}) as response:
            if response.status == 404:
                return None
            if response.status != 200:
                raise GitHubStoreError(f"consulta de sha falló: HTTP {response.status}")
            payload = await response.json()
        return payload.get("sha")

    async def push(self, source: Path, message: str = "chore: sincronizar base de datos") -> bool:
        """Publica solo sobre la versión remota exacta de la que partió esta instancia."""
        data = await asyncio.to_thread(snapshot_sqlite, source)
        if not data:
            return False
        digest = hashlib.sha256(data).hexdigest()

        if not _is_valid_sqlite_bytes(data):
            logger.error(
                "Se omite publicar una copia SQLite inválida; el respaldo remoto no se modifica."
            )
            return False

        if not self._baseline_ready:
            try:
                await self.pull(source)
            except Exception:
                logger.exception(
                    "No se pudo fijar la versión remota de partida; se bloquea la publicación"
                )
                return False
        if not self._baseline_ready:
            logger.error(
                "No se publica la base: la versión local y la remota requieren reconciliación."
            )
            return False

        if digest == self._last_hash:
            return False

        conflict_marker = source.with_name(source.name + ".sync-conflict")
        blocked_remote_sha: str | None = None
        marker_exists = conflict_marker.exists()
        if marker_exists:
            try:
                marker_lines = conflict_marker.read_text(encoding="utf-8").splitlines()
                blocked_digest = marker_lines[0]
                if len(marker_lines) < 2:
                    raise ValueError("falta el SHA remoto del conflicto")
                blocked_remote_sha = marker_lines[1] or None
                manual_conflict = len(marker_lines) > 2 and marker_lines[2] == "manual"
            except (OSError, IndexError, ValueError):
                logger.error(
                    "La marca de conflicto está incompleta o ilegible; se bloquea la "
                    "sincronización automática para proteger la copia remota."
                )
                return False
            if manual_conflict:
                logger.error(
                    "La sincronización está bloqueada por divergencia entre las bases; "
                    "requiere reconciliación manual."
                )
                return False
            if blocked_digest == digest:
                logger.error(
                    "Se omite sincronizar la misma copia local: GitHub detectó un conflicto. "
                    "La copia remota se conserva y requiere reconciliación."
                )
                return False

        body: dict[str, str] = {
            "message": message,
            "content": base64.b64encode(data).decode("ascii"),
            "branch": self.branch,
        }
        async with aiohttp.ClientSession(headers=self._headers) as session:
            current_sha = await self._remote_sha(session)
            if current_sha != self._base_remote_sha:
                conflict_marker.write_text(
                    f"{digest}\n{current_sha or ''}\nmanual\n",
                    encoding="utf-8",
                )
                self._baseline_ready = False
                logger.error(
                    "El respaldo remoto cambió desde que esta instancia lo descargó. "
                    "Se bloquea la publicación para no sobrescribir datos de otra instancia."
                )
                return False

            if marker_exists and current_sha != blocked_remote_sha:
                logger.error(
                    "La copia remota cambió desde el último conflicto; se bloquea el "
                    "respaldo automático para evitar sobrescribir datos remotos más nuevos."
                )
                return False

            if self._base_remote_sha:
                body["sha"] = self._base_remote_sha
            else:
                body.pop("sha", None)

            async with session.put(self._contents_url, json=body) as response:
                if response.status in (200, 201):
                    payload = await response.json()
                    published_sha = (payload.get("content") or {}).get("sha")
                    self._last_hash = digest
                    if published_sha:
                        self._base_remote_sha = published_sha
                        self._baseline_ready = True
                    else:
                        # Sin el SHA devuelto no se permite publicar otra vez hasta
                        # volver a comparar la base con el contenido remoto.
                        self._baseline_ready = False
                    conflict_marker.unlink(missing_ok=True)
                    logger.info("Base publicada en GitHub (%s bytes)", len(data))
                    return True

                text = await response.text()
                if response.status in (409, 422):
                    conflict_marker.write_text(
                        f"{digest}\n{self._base_remote_sha or ''}\n",
                        encoding="utf-8",
                    )
                    logger.error(
                        "Conflicto al publicar la base (HTTP %s). No se reintentará "
                        "la misma fotografía para evitar sobrescribir una copia remota más nueva: %s",
                        response.status, text[:300],
                    )
                    return False
                logger.warning("push falló: HTTP %s %s", response.status, text[:300])
                return False


async def sync_loop(store: GitHubStore, db_path: Path, interval: int) -> None:
    """Publica la base cada ``interval`` segundos mientras el bot está vivo."""
    while True:
        await asyncio.sleep(interval)
        try:
            await store.push(db_path)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Falló la sincronización con GitHub")
