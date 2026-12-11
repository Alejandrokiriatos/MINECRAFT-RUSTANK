"""Árbol de talentos de combate. Valores y cadencia provisionales sujetos a balance."""
from __future__ import annotations

# Se gana un punto en los niveles 10, 15, 20 ... 60: 11 puntos como máximo.
def talent_points_earned(level: int) -> int:
    return 0 if level < 10 else 1 + (min(60, int(level)) - 10) // 5


EFFECTS = {
    "damage_bonus": {"per_rank": 0.02, "description": "Daño de ataques y técnicas +2% por rango."},
    "defense_flat": {"per_rank": 1, "description": "Defensa permanente +1 por rango."},
    "ability_bonus": {"per_rank": 0.04, "description": "Daño de técnicas activas +4% por rango."},
    "pierce_bonus": {"per_rank": 1, "description": "Penetración de armadura de técnicas +1 por rango."},
    "shield_bonus": {"per_rank": 2, "description": "Escudos de técnicas +2 por rango."},
    "elite_bonus": {"per_rank": 0.05, "description": "Daño contra élites y jefes +5% por rango."},
}

# Los nombres dan identidad temática a cada clase; los seis efectos son comunes
# para que la elección se centre en el estilo de combate y pueda balancearse.
NAMES = {
    "bastion": ["Impacto de asedio", "Muralla interior", "Fractura de placas", "Técnica inquebrantable", "Guardia acumulada", "Cazador de colosos"],
    "juramentado": ["Filo del voto", "Fe inamovible", "Luz perforante", "Juramento perfeccionado", "Escudo de fe", "Juicio de herejes"],
    "rastreador": ["Flecha certera", "Paso vigilante", "Punta perforante", "Puntería avanzada", "Trampa reforzada", "Rastreo de monstruos"],
    "duelista": ["Filo preciso", "Guardia ágil", "Estocada penetrante", "Ritmo mortal", "Parada experta", "Verdugo de élites"],
    "luminar": ["Luz ofensiva", "Manto sereno", "Rayo penetrante", "Canalización radiante", "Círculo fortalecido", "Exorcista"],
    "tempestario": ["Pulso de tormenta", "Piel de vendaval", "Rayo perforante", "Conducción elemental", "Barrera de viento", "Cazatormentas"],
    "arcanista": ["Enfoque arcano", "Prisma firme", "Ruptura de guardia", "Sobrecarga arcana", "Prisma reforzado", "Destructor de guardianes"],
    "vinculador": ["Lazo de dolor", "Vínculo resistente", "Drenaje profundo", "Canal compartido", "Barrera de almas", "Devorador de élites"],
    "guardaverde": ["Espinas vivas", "Corteza antigua", "Raíz penetrante", "Savia potente", "Escudo natural", "Guardián ancestral"],
    "sepulcral": ["Toque funesto", "Manto funerario", "Lanza espectral", "Eco fortalecido", "Velo de tumbas", "Juez del umbral"],
}

SPECS = [
    ("damage_bonus", 10, 0, "Ofensiva", "Mejora el daño de tus golpes y técnicas."),
    ("defense_flat", 10, 0, "Temple", "Refuerza tu defensa en todos los encuentros."),
    ("pierce_bonus", 10, 0, "Penetración", "Tus técnicas atraviesan mejor la armadura."),
    ("ability_bonus", 20, 3, "Dominio", "Aumenta el daño de tus cinco técnicas activas."),
    ("shield_bonus", 20, 3, "Protección", "Potencia los escudos generados por tus técnicas."),
    ("elite_bonus", 30, 6, "Cazador", "Aumenta el daño contra criaturas de élite y jefes."),
]

CLASS_TALENTS: dict[str, list[dict]] = {}
for class_id, labels in NAMES.items():
    nodes = []
    for index, (effect, unlock_level, min_spent, category, description) in enumerate(SPECS):
        nodes.append({
            "id": f"{class_id}_{effect}",
            "class_id": class_id,
            "name": labels[index],
            "effect": effect,
            "per_rank": EFFECTS[effect]["per_rank"],
            "unlock_level": unlock_level,
            "min_points_spent": min_spent,
            "category": category,
            "description": description,
            "max_rank": 3,
        })
    CLASS_TALENTS[class_id] = nodes


def get_class_talents(class_id: str) -> list[dict]:
    return [dict(node) for node in CLASS_TALENTS.get(class_id, [])]


def get_talent_node(class_id: str, talent_id: str) -> dict | None:
    return next(
        (dict(node) for node in CLASS_TALENTS.get(class_id, []) if node["id"] == talent_id),
        None,
    )


def calculate_talent_effects(class_id: str, ranks: dict[str, int]) -> dict[str, float]:
    totals = {effect: 0.0 for effect in EFFECTS}
    for node in CLASS_TALENTS.get(class_id, []):
        rank = max(0, min(int(ranks.get(node["id"], 0)), int(node["max_rank"])))
        totals[node["effect"]] += float(node["per_rank"]) * rank
    return totals


def talent_points_remaining(level: int, ranks: dict[str, int]) -> int:
    return max(0, talent_points_earned(level) - sum(int(rank) for rank in ranks.values()))
