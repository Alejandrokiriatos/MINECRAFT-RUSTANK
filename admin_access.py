"""Control de acceso administrativo basado en IDs de Telegram."""
from __future__ import annotations

import os
import re


def parse_admin_ids(raw: str | None) -> frozenset[int]:
    """Convierte una lista separada por comas en IDs positivos y válidos."""
    if not raw:
        return frozenset()
    values: set[int] = set()
    for part in raw.split(","):
        token = part.strip()
        if not re.fullmatch(r"[0-9]+", token):
            continue
        value = int(token)
        if value > 0:
            values.add(value)
    return frozenset(values)


def is_admin(telegram_id: int | None) -> bool:
    """Comprueba la identidad numérica contra la lista privada del entorno."""
    if telegram_id is None:
        return False
    return int(telegram_id) in parse_admin_ids(os.getenv("ADMIN_TELEGRAM_IDS", ""))
