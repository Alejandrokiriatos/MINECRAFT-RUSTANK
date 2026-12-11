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

    async def pull(self, destination: Path) -> bool:
        """Descarga la base remota si existe. Devuelve True si la restauró."""
        destination.parent.mkdir(parents=True, exist_ok=True)
        async with aiohttp.ClientSession(headers=self._headers) as session:
            async with session.get(self._contents_url, params={"ref": self.branch}) as response:
                if response.status == 404:
                    logger.info("Sin base remota en %s; se creará una nueva", self.path)
                    return False
                if response.status != 200:
                    raise GitHubStoreError(f"pull falló: HTTP {response.status}")
                payload = await response.json()
        content = base64.b64decode(payload.get("content", ""))
        if not content:
            return False
        destination.write_bytes(content)
        self._last_hash = hashlib.sha256(content).hexdigest()
        logger.info("Base restaurada desde GitHub (%s bytes)", len(content))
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
        """Publica la base si cambió desde el último envío."""
        data = await asyncio.to_thread(snapshot_sqlite, source)
        if not data:
            return False
        digest = hashlib.sha256(data).hexdigest()
        if digest == self._last_hash:
            return False

        body: dict[str, str] = {
            "message": message,
            "content": base64.b64encode(data).decode("ascii"),
            "branch": self.branch,
        }
        async with aiohttp.ClientSession(headers=self._headers) as session:
            for attempt in range(2):
                sha = await self._remote_sha(session)
                if sha:
                    body["sha"] = sha
                else:
                    body.pop("sha", None)
                async with session.put(self._contents_url, json=body) as response:
                    if response.status in (200, 201):
                        self._last_hash = digest
                        logger.info("Base publicada en GitHub (%s bytes)", len(data))
                        return True
                    if response.status in (409, 422) and attempt == 0:
                        continue
                    text = await response.text()
                    logger.warning("push falló: HTTP %s %s", response.status, text[:300])
                    return False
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
