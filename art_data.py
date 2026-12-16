"""Registro de arte del juego: imagen por ID de enemigo/objeto/región.

Las imágenes viven en ``assets/`` y se sirven desde la app web con caché
larga. Deben ser ligeras (WebP, ~720 px, decenas de KB) para la conexión
en Cuba. Añadir arte nuevo = guardar el archivo y registrar aquí su ruta;
bot y app leen este mismo registro. Un ID sin entrada simplemente no
muestra imagen (el juego sigue siendo de texto).
"""
from __future__ import annotations

# Jefes y enemigos: assets/bosses/<id>.webp o assets/enemies/<id>.webp
ENEMY_ART: dict[str, str] = {
    "chamber_sentinel": "/app/assets/bosses/chamber_sentinel.webp",
}

# Objetos: assets/items/<id>.webp
ITEM_ART: dict[str, str] = {}

# Clases: assets/classes/<id>.webp (retrato fondo blanco, Mi equipo y creación)
CLASS_ART: dict[str, str] = {
    cid: f"/app/assets/classes/{cid}.webp"
    for cid in ("bastion", "juramentado", "rastreador", "duelista", "luminar",
                "tempestario", "arcanista", "vinculador", "guardaverde",
                "sepulcral")
}

# Regiones y mazmorras: assets/regions/<id>.webp
REGION_ART: dict[str, str] = {}
DUNGEON_ART: dict[str, str] = {
    "camera_cartografica": "/app/assets/bosses/chamber_sentinel.webp",
}


def enemy_art(enemy_id: str | None) -> str | None:
    return ENEMY_ART.get(enemy_id or "")


def item_art(item_id: str | None) -> str | None:
    return ITEM_ART.get(item_id or "")


def dungeon_art(dungeon_id: str | None) -> str | None:
    return DUNGEON_ART.get(dungeon_id or "")


def class_art(class_id: str | None) -> str | None:
    return CLASS_ART.get(class_id or "")
