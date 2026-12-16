"""Preparación del reinicio total de GAME ANK (decisión del propietario).

Orden seguro acordado el 2026-12-16:
1. Registro por Gmail + Configuración en vivo.
2. El propietario se registra con su Gmail y consta como Owner
   (variable privada ``OWNER_EMAIL`` y/o rango persistido).
3. Archivo privado de la base actual fuera del juego.
4. Base limpia nueva conservando solo la credencial del propietario
   (sin personajes ni progreso de nadie).
5. Despliegue con ``GAME_ANK_TELEGRAM_DISABLED=1``: solo app/API.

Este módulo NO se ejecuta solo. La CLI exige la frase de confirmación
exacta y se niega a actuar si el Gmail del propietario no está
verificado en la base actual. Probado con bases sintéticas.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sqlite3
import time
from pathlib import Path

from admin_system import _canonical_gmail
from database import GameDatabase
from github_store import GitHubStore, is_valid_sqlite_database, snapshot_sqlite

CONFIRM_PHRASE = "REINICIO TOTAL GAME ANK"


def owner_credential(db_path: Path, owner_email: str) -> dict:
    """Credencial verificada del propietario en la base actual."""
    canonical = _canonical_gmail(owner_email)
    if not canonical:
        raise RuntimeError("OWNER_EMAIL no es un Gmail válido.")
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        columns = {r[1] for r in conn.execute(
            "PRAGMA table_info(account_credentials)")}
        google = "google_sub" if "google_sub" in columns else "NULL AS google_sub"
        row = conn.execute(
            "SELECT account_id, email, email_normalized, password_hash, "
            f"email_verified_at, {google} FROM account_credentials "
            "WHERE email_normalized=?", (canonical,)).fetchone()
    finally:
        conn.close()
    if row is None or not row["email_verified_at"] or not (
            row["password_hash"] or row["google_sub"]):
        raise RuntimeError(
            "El propietario aún no se registró y verificó su Gmail en la "
            "base actual: no se reinicia nada.")
    return dict(row)


def build_clean_database(target: Path, credential: dict,
                         now: float | None = None) -> Path:
    """Base limpia con solo la cuenta Gmail del propietario como Owner."""
    now = time.time() if now is None else now
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    db = GameDatabase(target)
    db.initialize()
    owner_id = -1
    with db.connection() as conn:
        conn.execute(
            "INSERT INTO users(telegram_id, username, first_name) "
            "VALUES(?,NULL,NULL)", (owner_id,))
        conn.execute(
            "INSERT INTO account_credentials(account_id, email, "
            "email_normalized, password_hash, email_verified_at, "
            "google_sub, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?)",
            (owner_id, credential["email"], credential["email_normalized"],
             credential["password_hash"], credential["email_verified_at"],
             credential.get("google_sub"), now, now))
        conn.execute(
            "INSERT INTO account_admin_state(telegram_id, rank, updated_by) "
            "VALUES(?, 'owner', ?)", (owner_id, owner_id))
        conn.execute(
            "INSERT INTO admin_audit_log(idempotency_key, actor_id, "
            "target_telegram_id, action, reason, before_json, after_json) "
            "VALUES(?,?,?,?,?,?,?)",
            (f"reset-total-{int(now)}", owner_id, owner_id, "set_rank",
             "Reinicio total ordenado por el propietario; cuenta Gmail "
             "propietaria conservada como Owner en la base nueva.",
             "{}", '{"rank": "owner"}'))
    if not is_valid_sqlite_database(target):
        raise RuntimeError("La base limpia no pasó la validación.")
    return target


def prepare_reset(current_path: Path, archive_path: Path, clean_path: Path,
                  owner_email: str) -> dict:
    """Archiva la base actual y construye la limpia, sin tocar producción."""
    if not is_valid_sqlite_database(current_path):
        raise RuntimeError("La base actual no es válida: no se reinicia nada.")
    credential = owner_credential(current_path, owner_email)
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    archive_path.write_bytes(snapshot_sqlite(current_path))
    if not is_valid_sqlite_database(archive_path):
        raise RuntimeError("El archivo privado no pasó la validación.")
    build_clean_database(clean_path, credential)
    return {
        "archive": str(archive_path),
        "clean": str(clean_path),
        "owner_email": credential["email"],
    }


async def execute_production_reset(confirm: str) -> dict:
    """Fase final: archivo privado en el repo de datos + base limpia.

    Solo debe llamarse cuando el propietario ya se registró con su Gmail
    y consta como Owner. Publica primero el archivo en una ruta de
    archivo del repositorio privado de datos y después la base limpia en
    la ruta principal; el despliegue posterior debe llevar
    GAME_ANK_TELEGRAM_DISABLED=1.
    """
    if confirm != CONFIRM_PHRASE:
        raise RuntimeError("Falta la frase de confirmación exacta.")
    token = os.getenv("GH_TOKEN", "").strip()
    repo = os.getenv("GH_DATA_REPO", "").strip()
    path = os.getenv("GH_DATA_PATH", "kame_ank.sqlite3").strip()
    branch = os.getenv("GH_DATA_BRANCH", "main").strip() or "main"
    owner_email = os.getenv("OWNER_EMAIL", "").strip()
    if not token or not repo or not owner_email:
        raise RuntimeError(
            "Faltan GH_TOKEN/GH_DATA_REPO/OWNER_EMAIL en el entorno privado.")
    workdir = Path(os.getenv("DATA_DIR", "data")).expanduser()
    current = workdir / "pre-reset-current.sqlite3"
    store = GitHubStore(token, repo, path, branch)
    if not await store.pull(current) and not current.exists():
        raise RuntimeError("No se pudo descargar la base actual.")
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    archive_local = workdir / f"archive-pre-reset-{stamp}.sqlite3"
    clean_local = workdir / "clean-after-reset.sqlite3"
    result = prepare_reset(current, archive_local, clean_local, owner_email)
    archive_store = GitHubStore(
        token, repo, f"archive/pre-reset-{stamp}.sqlite3", branch)
    if not await archive_store.push(
            archive_local, "chore: archivo privado previo al reinicio total"):
        raise RuntimeError("No se pudo publicar el archivo privado.")
    clean_store = GitHubStore(token, repo, path, branch)
    await clean_store.pull(workdir / "pre-reset-check.sqlite3")
    if not await clean_store.push(
            clean_local, "chore: reinicio total, base limpia solo con Owner"):
        raise RuntimeError("No se pudo publicar la base limpia.")
    result["archive_remote_path"] = archive_store.path
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reinicio total de GAME ANK (ver docstring del módulo).")
    parser.add_argument("--execute-production", action="store_true",
                        help="Ejecuta la fase final contra el repo de datos.")
    parser.add_argument("--confirm", default="",
                        help=f"Debe ser exactamente: {CONFIRM_PHRASE}")
    args = parser.parse_args()
    if not args.execute_production:
        print("Preparación solamente: no se tocó ninguna base. "
              "Lee el procedimiento en README/ARCHIVO_MAESTRO.")
        return
    result = asyncio.run(execute_production_reset(args.confirm))
    print(f"Archivo privado: {result['archive_remote_path']}")
    print("Base limpia publicada. Despliega con "
          "GAME_ANK_TELEGRAM_DISABLED=1 y verifica /health y /app.")


if __name__ == "__main__":
    main()
