"""Prueba de extremo a extremo de GitHubStore contra un repositorio privado aislado.

No usa GH_TOKEN/GH_DATA_REPO para escribir. Requiere GH_STAGING_TOKEN y
GH_STAGING_REPO separados, y rechaza explícitamente el repositorio de producción.
Crea un archivo SQLite con datos ficticios bajo un nombre único y lo elimina al
terminar. Nunca lee ni modifica la base real de GAME ANK.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sqlite3
import tempfile
import uuid
from pathlib import Path
from typing import Mapping

import aiohttp

from database import GameDatabase
from github_store import GitHubStore, snapshot_sqlite

API_BASE = "https://api.github.com"


def load_staging_config(env: Mapping[str, str]) -> dict[str, str]:
    """Carga solo credenciales de staging y falla ante cualquier ruta a producción."""
    token = env.get("GH_STAGING_TOKEN", "").strip()
    repository = env.get("GH_STAGING_REPO", "").strip()
    production_repo = env.get("GH_DATA_REPO", "").strip()
    production_token = env.get("GH_TOKEN", "").strip()
    branch = env.get("GH_STAGING_BRANCH", "main").strip() or "main"
    prefix = env.get("GH_STAGING_PATH_PREFIX", "sync-probes").strip().strip("/")

    if not token:
        raise RuntimeError("Falta GH_STAGING_TOKEN; no se utilizarán las credenciales de producción.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise RuntimeError("GH_STAGING_REPO debe tener el formato propietario/repositorio.")
    if production_repo and repository.casefold() == production_repo.casefold():
        raise RuntimeError("El repositorio de staging no puede ser GAME-ANK-DATA ni el repositorio de producción configurado.")
    if production_token and token == production_token:
        raise RuntimeError("GH_STAGING_TOKEN debe ser una credencial separada de GH_TOKEN.")
    if not prefix or any(part in ("", ".", "..") for part in prefix.split("/")):
        raise RuntimeError("GH_STAGING_PATH_PREFIX no es una ruta segura.")
    return {
        "token": token,
        "repository": repository,
        "branch": branch,
        "path_prefix": prefix,
    }


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _validate_staging_repository_metadata(metadata: Mapping[str, object]) -> None:
    """Exige repositorio privado y permiso de escritura confirmado por GitHub."""
    if metadata.get("private") is not True:
        raise RuntimeError("El repositorio de staging debe ser privado; no se escribirá en uno público.")
    permissions = metadata.get("permissions")
    if not isinstance(permissions, Mapping) or permissions.get("push") is not True:
        raise RuntimeError(
            "GitHub no confirmó el permiso de escritura de la credencial de staging; no se publicará ninguna prueba."
        )


async def _assert_private_repository(session: aiohttp.ClientSession, repository: str) -> None:
    async with session.get(f"{API_BASE}/repos/{repository}") as response:
        if response.status != 200:
            raise RuntimeError(
                f"No se pudo verificar el repositorio privado de staging (HTTP {response.status})."
            )
        metadata = await response.json()
    _validate_staging_repository_metadata(metadata)


async def _delete_probe(
    session: aiohttp.ClientSession, repository: str, path: str, branch: str
) -> None:
    """Elimina exclusivamente el archivo único creado por esta ejecución."""
    url = f"{API_BASE}/repos/{repository}/contents/{path}"
    async with session.get(url, params={"ref": branch}) as response:
        if response.status == 404:
            return
        if response.status != 200:
            raise RuntimeError(f"No se pudo consultar el archivo temporal para limpiarlo (HTTP {response.status}).")
        payload = await response.json()
    sha = payload.get("sha")
    if not sha:
        raise RuntimeError("GitHub no devolvió el SHA del archivo temporal; se conserva para revisión manual.")
    body = {
        "message": "test: remove temporary GAME ANK sync probe",
        "sha": sha,
        "branch": branch,
    }
    async with session.delete(url, json=body) as response:
        if response.status not in (200, 204):
            raise RuntimeError(f"No se pudo eliminar el archivo temporal de staging (HTTP {response.status}).")


async def run_staging_check(env: Mapping[str, str] | None = None) -> dict[str, object]:
    config = load_staging_config(os.environ if env is None else env)
    token = config["token"]
    repository = config["repository"]
    branch = config["branch"]
    path = f"{config['path_prefix']}/probe-{uuid.uuid4().hex}.sqlite3"
    report: dict[str, object] = {
        "repository": repository,
        "branch": branch,
        "result": "failed",
        "probe_file": path,
        "checks": {},
    }

    async with aiohttp.ClientSession(headers=_headers(token)) as session:
        await _assert_private_repository(session, repository)
        try:
            with tempfile.TemporaryDirectory(prefix="game-ank-sync-probe-") as directory:
                root = Path(directory)
                local_a = root / "instance-a.sqlite3"
                local_b = root / "instance-b.sqlite3"
                restored = root / "restored.sqlite3"

                db = GameDatabase(local_a)
                db.initialize()
                test_user_id = 9_876_543_210
                db.upsert_user(test_user_id, "sync_probe", "Sync Probe")
                character_id = db.create_character(
                    test_user_id, "Sync Probe Hero", "pacto", "auralis", "bastion"
                )
                if not db.add_item(character_id, "aster_blade", 2):
                    raise RuntimeError("No se pudo preparar el objeto ficticio de prueba.")
                if not db.start_quest(character_id, "caravana_01"):
                    raise RuntimeError("No se pudo preparar la misión ficticia de prueba.")

                store_a = GitHubStore(token, repository, path, branch)
                # El archivo tiene un nombre UUID nuevo: el 404 inicial debe ser
                # ausencia real, no una base previa que pueda contener progreso.
                await store_a.pull(local_a)
                if not await store_a.push(local_a):
                    raise RuntimeError("No se pudo publicar la primera copia ficticia en staging.")
                report["checks"] = {"private_repository": True, "initial_push": True}

                # Una segunda instancia parte exactamente de la misma copia remota.
                local_b.write_bytes(snapshot_sqlite(local_a))
                store_b = GitHubStore(token, repository, path, branch)
                await store_b.pull(local_b)

                with sqlite3.connect(local_a) as connection:
                    connection.execute(
                        "UPDATE users SET username='writer_a' WHERE telegram_id=?",
                        (test_user_id,),
                    )
                if not await store_a.push(local_a):
                    raise RuntimeError("La instancia A no pudo publicar su actualización.")

                with sqlite3.connect(local_b) as connection:
                    connection.execute(
                        "UPDATE users SET first_name='Stale Writer B' WHERE telegram_id=?",
                        (test_user_id,),
                    )
                if await store_b.push(local_b):
                    raise RuntimeError("La instancia B sobrescribió una copia remota más reciente.")
                conflict_marker = local_b.with_name(local_b.name + ".sync-conflict")
                if not conflict_marker.exists():
                    raise RuntimeError("La instancia B fue bloqueada, pero no dejó la marca de conflicto esperada.")

                report["checks"].update({
                    "second_instance_baseline": True,
                    "newer_remote_wins": True,
                    "stale_writer_blocked": True,
                    "conflict_marker_created": True,
                })

                # Verifica qué quedó realmente en GitHub después del bloqueo.
                store_verify = GitHubStore(token, repository, path, branch)
                if not await store_verify.pull(restored):
                    raise RuntimeError("No se pudo restaurar la copia remota para verificarla.")
                with sqlite3.connect(restored) as connection:
                    user = connection.execute(
                        "SELECT username,first_name FROM users WHERE telegram_id=?",
                        (test_user_id,),
                    ).fetchone()
                    character = connection.execute(
                        "SELECT id,name FROM characters WHERE telegram_id=?",
                        (test_user_id,),
                    ).fetchone()
                    items = connection.execute(
                        "SELECT item_id,quantity FROM inventory WHERE character_id=? AND item_id='aster_blade'",
                        (character_id,),
                    ).fetchone()
                    quest = connection.execute(
                        "SELECT status FROM quest_progress WHERE character_id=? AND quest_id='caravana_01'",
                        (character_id,),
                    ).fetchone()

                if user != ("writer_a", "Sync Probe") or not character or character[1] != "Sync Probe Hero":
                    raise RuntimeError("La copia restaurada no conserva los datos ficticios esperados.")
                if not items or items[1] != 2 or not quest or quest[0] != "active":
                    raise RuntimeError("La copia restaurada perdió inventario o misión.")
                report["checks"].update({
                    "remote_restore": True,
                    "character_preserved": True,
                    "inventory_preserved": True,
                    "quest_preserved": True,
                })

            report["result"] = "passed"
        finally:
            try:
                await _delete_probe(session, repository, path, branch)
                report["cleanup"] = "removed"
            except Exception as cleanup_error:
                report["cleanup"] = f"manual_cleanup_required: {type(cleanup_error).__name__}"
                report["cleanup_path"] = path

    return report


def main() -> int:
    try:
        report = asyncio.run(run_staging_check())
    except Exception as error:
        report = {
            "result": "failed",
            "error": str(error),
            "hint": "Revisa GH_STAGING_TOKEN, GH_STAGING_REPO y los permisos del repositorio privado aislado.",
        }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("result") == "passed" and report.get("cleanup") == "removed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
