"""Sistema de profesiones: aprendizaje, farmeo, fabricación y consumibles.

Todo validado en servidor, transacciones BEGIN IMMEDIATE e idempotencia por
enfriamiento/cargas. Sin XP de personaje por recolectar.
"""
from __future__ import annotations

import math
import random
import time
from typing import Any

from item_data import get_item
from combat_data import ENEMIES
from profession_data import (
    COLOR_LABELS, GATHER_COOLDOWN_SECONDS, LEARN_COST, MAIN_PROFESSIONS,
    NODES, PROFESSIONS, RANKS, RANK_UNLOCK_COST, RECIPES, REGIONS,
    REGION_NAMES, SKILL_GAIN_CHANCE, SKINNING_YIELDS, TOOL_COST,
    TOOL_TIER_NAMES, effect_summary, material_id, meat_id, rank_for_cap,
    recipes_for, skill_color, skinning_required,
)

def initialize_profession_schema(conn) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS character_professions (
            character_id INTEGER NOT NULL,
            profession_id TEXT NOT NULL,
            skill INTEGER NOT NULL DEFAULT 1 CHECK(skill BETWEEN 1 AND 300),
            cap INTEGER NOT NULL DEFAULT 75 CHECK(cap IN (75,150,225,300)),
            tool_tier INTEGER NOT NULL DEFAULT 0 CHECK(tool_tier BETWEEN 0 AND 3),
            last_gather_at REAL NOT NULL DEFAULT 0,
            learned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY(character_id, profession_id),
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS profession_node_state (
            node_id TEXT PRIMARY KEY,
            charges INTEGER NOT NULL,
            respawn_at REAL NOT NULL DEFAULT 0
        );
        -- Cada personaje tiene su propio agotamiento de nodos. La tabla global
        -- antigua se conserva para no romper datos de versiones anteriores.
        CREATE TABLE IF NOT EXISTS character_profession_node_state (
            character_id INTEGER NOT NULL,
            node_id TEXT NOT NULL,
            charges INTEGER NOT NULL,
            respawn_at REAL NOT NULL DEFAULT 0,
            PRIMARY KEY(character_id, node_id),
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS character_buffs (
            character_id INTEGER NOT NULL,
            buff_key TEXT NOT NULL,
            attack_bonus INTEGER NOT NULL DEFAULT 0,
            defense_bonus INTEGER NOT NULL DEFAULT 0,
            expires_at REAL NOT NULL,
            PRIMARY KEY(character_id, buff_key),
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS character_skinning (
            character_id INTEGER PRIMARY KEY,
            enemy_id TEXT NOT NULL,
            region TEXT NOT NULL,
            tier INTEGER NOT NULL,
            expires_at REAL NOT NULL,
            FOREIGN KEY(character_id) REFERENCES characters(id) ON DELETE CASCADE
        );
    """)

    # Conserva el estado global previo como punto de partida para los
    # personajes que ya tenían aprendida la profesión. Después, cada uno
    # progresa con sus propias cargas independientes.
    for node_id, node in NODES.items():
        conn.execute(
            """INSERT OR IGNORE INTO character_profession_node_state(
                   character_id,node_id,charges,respawn_at)
               SELECT cp.character_id, ?, pns.charges, pns.respawn_at
               FROM character_professions cp
               JOIN profession_node_state pns ON pns.node_id=?
               WHERE cp.profession_id=?""",
            (node_id, node_id, node["profession"]))

class ProfessionError(ValueError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status

def get_professions(db: Any, character_id: int) -> list[dict]:
    with db.connection() as conn:
        rows = conn.execute(
            "SELECT * FROM character_professions WHERE character_id=?",
            (character_id,)).fetchall()
    return [dict(r) for r in rows]

def _prof_row(conn, character_id: int, profession_id: str):
    return conn.execute(
        "SELECT * FROM character_professions WHERE character_id=? AND profession_id=?",
        (character_id, profession_id)).fetchone()

def has_crafter_skill_for_item(db: Any, character_id: int, item_id: str) -> bool:
    for recipe in RECIPES.values():
        if recipe["product_id"] == item_id:
            with db.connection() as conn:
                row = _prof_row(conn, character_id, recipe["profession"])
            return bool(row) and int(row["skill"]) >= recipe["skill_required"]
    return False

def _record_profession_gold(conn, character_id: int, amount: int,
                             category: str, description: str) -> None:
    balance = conn.execute("SELECT gold FROM characters WHERE id=?", (character_id,)).fetchone()
    if not balance or not amount:
        return
    conn.execute(
        """INSERT INTO gold_transactions(character_id,amount,balance_after,category,description)
           VALUES(?,?,?,?,?)""",
        (character_id, -int(amount), int(balance["gold"]), category, description),
    )


def learn_profession(db: Any, character: dict, profession_id: str) -> dict:
    if profession_id not in PROFESSIONS:
        raise ProfessionError("Esa profesión no existe.")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if _prof_row(conn, character["id"], profession_id):
            raise ProfessionError("Ya tienes esa profesión.")
        main = [r for r in conn.execute(
            "SELECT profession_id FROM character_professions WHERE character_id=?",
            (character["id"],)).fetchall()
            if r["profession_id"] in MAIN_PROFESSIONS]
        if profession_id in MAIN_PROFESSIONS:
            if len(main) >= 2:
                raise ProfessionError(
                    "Ya tienes dos profesiones. Olvida una para aprender otra.")
            # Desde nivel 1, las dos (orden del propietario 2026-12-17).
        gold = conn.execute("SELECT gold FROM characters WHERE id=?",
                            (character["id"],)).fetchone()["gold"]
        if int(gold) < LEARN_COST:
            raise ProfessionError(f"El instructor cobra {LEARN_COST} de oro.")
        conn.execute("UPDATE characters SET gold=gold-? WHERE id=?",
                     (LEARN_COST, character["id"]))
        _record_profession_gold(conn, int(character["id"]), LEARN_COST,
                                "profession_training", "Aprender profesión")
        conn.execute(
            "INSERT INTO character_professions(character_id,profession_id) VALUES(?,?)",
            (character["id"], profession_id))
    return {"profession_id": profession_id,
            "message": f"Has aprendido {PROFESSIONS[profession_id]['name']}."}

def forget_profession(db: Any, character_id: int, profession_id: str) -> dict:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "DELETE FROM character_professions WHERE character_id=? AND profession_id=?",
            (character_id, profession_id))
        if cur.rowcount != 1:
            raise ProfessionError("No tienes esa profesión.")
    return {"message": f"Has olvidado {PROFESSIONS[profession_id]['name']} "
                       "y todo lo subido en ella."}

def unlock_rank(db: Any, character_id: int, profession_id: str) -> dict:
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = _prof_row(conn, character_id, profession_id)
        if not row:
            raise ProfessionError("No tienes esa profesión.")
        cap = int(row["cap"])
        if cap >= 300:
            raise ProfessionError("Ya eres Maestro.")
        if int(row["skill"]) < cap:
            raise ProfessionError(f"Sube primero a {cap} de habilidad.")
        cost = RANK_UNLOCK_COST[cap]
        gold = conn.execute("SELECT gold FROM characters WHERE id=?",
                            (character_id,)).fetchone()["gold"]
        if int(gold) < cost:
            raise ProfessionError(f"El instructor cobra {cost} de oro por el rango.")
        new_cap = cap + 75
        conn.execute("UPDATE characters SET gold=gold-? WHERE id=?",
                     (cost, character_id))
        _record_profession_gold(conn, int(character_id), cost,
                                "profession_rank", "Desbloquear rango de profesión")
        conn.execute(
            "UPDATE character_professions SET cap=? WHERE character_id=? AND profession_id=?",
            (new_cap, character_id, profession_id))
    return {"message": f"Nuevo rango: {rank_for_cap(new_cap)} (hasta {new_cap})."}

def buy_tool(db: Any, character_id: int, profession_id: str) -> dict:
    if PROFESSIONS.get(profession_id, {}).get("kind") != "gathering":
        raise ProfessionError("Solo las profesiones de recolección usan herramienta.")
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = _prof_row(conn, character_id, profession_id)
        if not row:
            raise ProfessionError("No tienes esa profesión.")
        tier = int(row["tool_tier"]) + 1
        if tier > 3:
            raise ProfessionError("Ya tienes la mejor herramienta.")
        cost = TOOL_COST[tier]
        gold = conn.execute("SELECT gold FROM characters WHERE id=?",
                            (character_id,)).fetchone()["gold"]
        if int(gold) < cost:
            raise ProfessionError(f"La herramienta cuesta {cost} de oro.")
        conn.execute("UPDATE characters SET gold=gold-? WHERE id=?",
                     (cost, character_id))
        _record_profession_gold(conn, int(character_id), cost,
                                "profession_tool", "Mejorar herramienta de profesión")
        conn.execute(
            "UPDATE character_professions SET tool_tier=? WHERE character_id=? AND profession_id=?",
            (tier, character_id, profession_id))
    return {"message": "Herramienta mejorada: aumenta la calidad y la posibilidad de materiales raros."}

def _gain_skill(conn, character_id: int, profession_id: str, required: int,
                rng: random.Random) -> int:
    row = _prof_row(conn, character_id, profession_id)
    skill, cap = int(row["skill"]), int(row["cap"])
    if skill >= cap:
        return skill
    color = skill_color(skill, required)
    if rng.random() < SKILL_GAIN_CHANCE[color]:
        skill += 1
        conn.execute(
            "UPDATE character_professions SET skill=? WHERE character_id=? AND profession_id=?",
            (skill, character_id, profession_id))
    return skill

def _add_item(conn, character_id: int, item_id: str, quantity: int) -> None:
    conn.execute(
        """INSERT INTO inventory(character_id,item_id,quantity) VALUES(?,?,?)
           ON CONFLICT(character_id,item_id) DO UPDATE SET quantity=quantity+?""",
        (character_id, item_id, quantity, quantity))

def _yield_roll(profession: str, tier: int, skill: int, required: int,
                tool_tier: int, rng: random.Random) -> list[tuple[str, int]]:
    """Tirada de farmeo: material común garantizado y extras de calidad."""
    advantage = max(0, skill - required)
    # La recolección básica siempre entrega al menos material común.
    # La habilidad y la herramienta mejoran la calidad, no bloquean el farmeo.
    rare = min(0.12, 0.045 + advantage * 0.001 + tool_tier * 0.015)
    uncommon = 0.13
    roll = rng.random()
    if roll < rare:
        return [(material_id(profession, tier, 2), 1),
                (material_id(profession, tier, 0), 1)]
    if roll < rare + uncommon:
        return [(material_id(profession, tier, 1), 1),
                (material_id(profession, tier, 0), rng.randint(1, 2))]
    return [(material_id(profession, tier, 0), rng.randint(1, 3))]

def gather(db: Any, character: dict, node_id: str,
           rng: random.Random | None = None) -> dict:
    rng = rng or random
    node = NODES.get(node_id)
    if not node:
        raise ProfessionError("Ese punto de recolección no existe.")
    now = time.time()
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = _prof_row(conn, character["id"], node["profession"])
        if not row:
            raise ProfessionError(
                f"Necesitas {PROFESSIONS[node['profession']]['name']} para recolectar aquí.")
        skill = int(row["skill"])
        if skill < node["skill_required"]:
            raise ProfessionError(
                f"Necesitas {PROFESSIONS[node['profession']]['name']} "
                f"{node['skill_required']} (tienes {skill}).")
        wait = GATHER_COOLDOWN_SECONDS - (now - float(row["last_gather_at"]))
        if wait > 0:
            raise ProfessionError(f"Espera {int(wait) + 1} s entre intentos.", 429)
        # El agotamiento es individual: un jugador no puede vaciar los
        # puntos de recolección de los demás.
        state = conn.execute(
            """SELECT * FROM character_profession_node_state
               WHERE character_id=? AND node_id=?""",
            (character["id"], node_id)).fetchone()
        charges = node["charges"] if not state else int(state["charges"])
        respawn_at = 0.0 if not state else float(state["respawn_at"])
        if charges <= 0:
            if now < respawn_at:
                raise ProfessionError(
                    "Ya agotaste este punto. Vuelve cuando se regenere.", 429)
            charges = node["charges"]
        charges -= 1
        new_respawn = now + node["respawn_seconds"] if charges <= 0 else respawn_at
        conn.execute(
            """INSERT INTO character_profession_node_state(
                   character_id,node_id,charges,respawn_at)
               VALUES(?,?,?,?) ON CONFLICT(character_id,node_id) DO UPDATE
               SET charges=excluded.charges, respawn_at=excluded.respawn_at""",
            (character["id"], node_id, charges, new_respawn))
        conn.execute(
            "UPDATE character_professions SET last_gather_at=? "
            "WHERE character_id=? AND profession_id=?",
            (now, character["id"], node["profession"]))
        loot = _yield_roll(node["profession"], node["tier"], skill,
                           node["skill_required"], int(row["tool_tier"]), rng)
        for item_id, qty in loot:
            _add_item(conn, character["id"], item_id, qty)
        new_skill = _gain_skill(conn, character["id"], node["profession"],
                                node["skill_required"], rng)
        ambush = bool(node["danger"] and rng.random() < 0.08)
    items = [{"item_id": i, "name": get_item(i)["name"], "quantity": q}
             for i, q in loot]
    return {"node": node["name"], "items": items, "skill": new_skill,
            "skill_up": new_skill > skill, "ambush": ambush,
            "message": "Has recolectado: " + ", ".join(
                f"{i['name']} ×{i['quantity']}" for i in items) + "."}

def _skin_yield(spec: dict, skill: int, required: int,
                tool_tier: int, rng: random.Random) -> list[tuple[str, int]]:
    """Tirada de Desuello: recurso propio del animal, común y raro regional."""
    advantage = max(0, skill - required)
    # Un cadáver válido siempre proporciona su recurso principal y común.
    # El progreso mejora la posibilidad de obtener además el recurso raro.
    rare_chance = min(0.12, 0.045 + advantage * 0.001 + tool_tier * 0.015)
    roll = rng.random()
    loot = [(spec["primary"], rng.randint(1, 2)), (spec["common"], 1)]
    if roll < rare_chance:
        loot.append((spec["rare"], 1))
    return loot

def register_skinning(db: Any, character_id: int, enemy: dict) -> None:
    # Solo bestias despellejables: cada una da su recurso (guía de Desuello).
    spec = SKINNING_YIELDS.get(enemy.get("id", ""))
    if not spec or enemy.get("rank") == "boss":
        return
    region = REGIONS[spec["tier"]]
    tier = spec["tier"]
    with db.connection() as conn:
        conn.execute(
            """INSERT INTO character_skinning(character_id,enemy_id,region,tier,expires_at)
               VALUES(?,?,?,?,?) ON CONFLICT(character_id) DO UPDATE SET
               enemy_id=excluded.enemy_id, region=excluded.region,
               tier=excluded.tier, expires_at=excluded.expires_at""",
            (character_id, enemy.get("id", ""), region, tier, time.time() + 600))

def skin(db: Any, character: dict, rng: random.Random | None = None) -> dict:
    rng = rng or random
    now = time.time()
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = _prof_row(conn, character["id"], "desuello")
        if not row:
            raise ProfessionError("Necesitas Desuello para despellejar.")
        pending = conn.execute(
            "SELECT * FROM character_skinning WHERE character_id=?",
            (character["id"],)).fetchone()
        if not pending or float(pending["expires_at"]) < now:
            raise ProfessionError("No hay cadáver reciente que despellejar.")
        tier = int(pending["tier"])
        enemy_id = str(pending["enemy_id"])
        spec = SKINNING_YIELDS.get(enemy_id)
        enemy = ENEMIES.get(enemy_id, {})
        required = (skinning_required(int(enemy.get("level", tier * 10 + 1)), tier)
                    if spec else tier * 75 + 1)
        skill = int(row["skill"])
        if skill < required:
            raise ProfessionError(
                f"Necesitas Desuello {required} para esta criatura (tienes {skill}).")
        wait = GATHER_COOLDOWN_SECONDS - (now - float(row["last_gather_at"]))
        if wait > 0:
            raise ProfessionError(f"Espera {int(wait) + 1} s entre intentos.", 429)
        conn.execute("DELETE FROM character_skinning WHERE character_id=?",
                     (character["id"],))
        conn.execute(
            "UPDATE character_professions SET last_gather_at=? "
            "WHERE character_id=? AND profession_id='desuello'",
            (now, character["id"]))
        if spec:
            loot = _skin_yield(spec, skill, required,
                               int(row["tool_tier"]), rng)
            if rng.random() < spec["meat_chance"]:
                loot.append((meat_id(tier), 1))
        else:  # cadáver antiguo de antes de la guía por animal
            loot = _yield_roll("desuello", tier, skill, required,
                               int(row["tool_tier"]), rng)
            if rng.random() < 0.5:
                loot.append((meat_id(tier), 1))
        for item_id, qty in loot:
            _add_item(conn, character["id"], item_id, qty)
        new_skill = _gain_skill(conn, character["id"], "desuello", required, rng)
    items = [{"item_id": i, "name": get_item(i)["name"], "quantity": q}
             for i, q in loot]
    enemy_name = enemy.get("name", "la criatura")
    return {"items": items, "skill": new_skill, "skill_up": new_skill > skill,
            "enemy_name": enemy_name,
            "message": (f"No salió nada útil de {enemy_name}." if not items else
                        f"Has despellejado a {enemy_name}: " + ", ".join(
                            f"{i['name']} ×{i['quantity']}" for i in items) + ".")}

def craft(db: Any, character: dict, recipe_id: str, quantity: int = 1,
          rng: random.Random | None = None) -> dict:
    rng = rng or random
    recipe = RECIPES.get(recipe_id)
    if not recipe:
        raise ProfessionError("Esa receta no existe.")
    quantity = max(1, min(int(quantity), 5))
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = _prof_row(conn, character["id"], recipe["profession"])
        if not row:
            raise ProfessionError(
                f"Necesitas {PROFESSIONS[recipe['profession']]['name']} para fabricar esto.")
        skill = int(row["skill"])
        if skill < recipe["skill_required"]:
            raise ProfessionError(
                f"Necesitas {PROFESSIONS[recipe['profession']]['name']} "
                f"{recipe['skill_required']} (tienes {skill}).")
        for item_id, qty in recipe["materials"].items():
            owned = conn.execute(
                "SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
                (character["id"], item_id)).fetchone()
            if not owned or int(owned["quantity"]) < qty * quantity:
                raise ProfessionError(
                    f"Te falta {get_item(item_id)['name']} "
                    f"(necesitas {qty * quantity}).")
        for item_id, qty in recipe["materials"].items():
            need = qty * quantity
            owned = int(conn.execute(
                "SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
                (character["id"], item_id)).fetchone()["quantity"])
            if owned == need:
                conn.execute(
                    "DELETE FROM inventory WHERE character_id=? AND item_id=?",
                    (character["id"], item_id))
            else:
                conn.execute(
                    "UPDATE inventory SET quantity=? WHERE character_id=? AND item_id=?",
                    (owned - need, character["id"], item_id))
        _add_item(conn, character["id"], recipe["product_id"], quantity)
        new_skill = skill
        for _ in range(quantity):
            new_skill = _gain_skill(conn, character["id"], recipe["profession"],
                                    recipe["skill_required"], rng)
    product = get_item(recipe["product_id"])
    return {"product": {"item_id": recipe["product_id"], "name": product["name"],
                        "quantity": quantity},
            "skill": new_skill, "skill_up": new_skill > skill,
            "message": f"Has fabricado {product['name']} ×{quantity}."}

def use_consumable(db: Any, character: dict, item_id: str) -> dict:
    item = get_item(item_id)
    if not item or item.get("kind") != "consumable" or not item.get("effect"):
        raise ProfessionError("Ese objeto no se puede usar así.")
    effect = item["effect"]
    now = time.time()
    with db.connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        owned = conn.execute(
            "SELECT quantity FROM inventory WHERE character_id=? AND item_id=?",
            (character["id"], item_id)).fetchone()
        if not owned:
            raise ProfessionError("No tienes ese objeto en la mochila.")
        if int(owned["quantity"]) == 1:
            conn.execute(
                "DELETE FROM inventory WHERE character_id=? AND item_id=?",
                (character["id"], item_id))
        else:
            conn.execute(
                "UPDATE inventory SET quantity=quantity-1 "
                "WHERE character_id=? AND item_id=?", (character["id"], item_id))
        healed = 0
        if effect.get("heal"):
            stats = conn.execute(
                "SELECT hp,max_hp FROM character_stats WHERE character_id=?",
                (character["id"],)).fetchone()
            healed = min(int(effect["heal"]),
                         int(stats["max_hp"]) - int(stats["hp"]))
            conn.execute(
                "UPDATE character_stats SET hp=hp+? WHERE character_id=?",
                (healed, character["id"]))
        if effect.get("buff_attack") or effect.get("buff_defense"):
            key = "comida" if effect.get("food") else "elixir"
            conn.execute(
                """INSERT INTO character_buffs(character_id,buff_key,attack_bonus,
                   defense_bonus,expires_at) VALUES(?,?,?,?,?)
                   ON CONFLICT(character_id,buff_key) DO UPDATE SET
                   attack_bonus=excluded.attack_bonus,
                   defense_bonus=excluded.defense_bonus,
                   expires_at=excluded.expires_at""",
                (character["id"], key, int(effect.get("buff_attack", 0)),
                 int(effect.get("buff_defense", 0)),
                 now + int(effect.get("minutes", 30)) * 60))
    parts = []
    if healed:
        parts.append(f"+{healed} de salud")
    if effect.get("buff_attack"):
        parts.append(f"+{effect['buff_attack']} de ataque")
    if effect.get("buff_defense"):
        parts.append(f"+{effect['buff_defense']} de defensa")
    return {"message": f"Has usado {item['name']}: " + ", ".join(parts) + "."}

def active_buffs(db: Any, character_id: int) -> tuple[int, int]:
    try:
        with db.connection() as conn:
            rows = conn.execute(
                "SELECT attack_bonus,defense_bonus FROM character_buffs "
                "WHERE character_id=? AND expires_at>?",
                (character_id, time.time())).fetchall()
    except Exception:
        return 0, 0
    return (sum(int(r["attack_bonus"]) for r in rows),
            sum(int(r["defense_bonus"]) for r in rows))

def active_buff_summary(db: Any, character_id: int) -> dict | None:
    """Bonos temporales vigentes para mostrarlos donde el jugador decide."""
    now = time.time()
    try:
        with db.connection() as conn:
            rows = conn.execute(
                "SELECT buff_key, attack_bonus, defense_bonus, expires_at "
                "FROM character_buffs WHERE character_id=? AND expires_at>?",
                (character_id, now)).fetchall()
    except Exception:
        return None
    if not rows:
        return None
    return {
        "attack_bonus": sum(int(r["attack_bonus"]) for r in rows),
        "defense_bonus": sum(int(r["defense_bonus"]) for r in rows),
        "minutes_left": max(1, math.ceil(
            (max(float(r["expires_at"]) for r in rows) - now) / 60)),
        "sources": sorted({str(r["buff_key"]) for r in rows}),
    }


def professions_view(db: Any, character: dict) -> dict:
    mine = {r["profession_id"]: r for r in get_professions(db, character["id"])}
    inventory = {r["item_id"]: int(r["quantity"])
                 for r in db.get_items(character["id"], "inventory")}
    now = time.time()
    with db.connection() as conn:
        node_states = {r["node_id"]: dict(r) for r in conn.execute(
            """SELECT * FROM character_profession_node_state
               WHERE character_id=?""", (character["id"],)).fetchall()}
        pending_skin = conn.execute(
            "SELECT * FROM character_skinning WHERE character_id=? AND expires_at>?",
            (character["id"], now)).fetchone()
    professions = []
    for pid, data in PROFESSIONS.items():
        row = mine.get(pid)
        entry = {"id": pid, **data, "learned": bool(row)}
        if row:
            tool_tier = int(row["tool_tier"])
            entry.update({"skill": int(row["skill"]), "cap": int(row["cap"]),
                          "rank": rank_for_cap(int(row["cap"])),
                          "tool_tier": tool_tier,
                          "tool_name": TOOL_TIER_NAMES.get(tool_tier, ""),
                          "tool_maxed": tool_tier >= 3 and data["kind"] == "gathering",
                          "next_rank_cost": RANK_UNLOCK_COST.get(int(row["cap"])),
                          "tool_cost": TOOL_COST.get(tool_tier + 1)})
            entry["recipes"] = []
            for recipe in recipes_for(pid):
                color = skill_color(int(row["skill"]), recipe["skill_required"])
                product = get_item(recipe["product_id"])
                entry["recipes"].append({
                    "id": recipe["id"], "name": recipe["name"],
                    "skill_required": recipe["skill_required"],
                    "color": color, "color_icon": COLOR_LABELS[color],
                    "product_id": recipe["product_id"],
                    "product": {
                        "name": product["name"], "kind": product.get("kind", ""),
                        "slot": product.get("slot"),
                        "attack": int(product.get("attack", 0)),
                        "defense": int(product.get("defense", 0)),
                        "description": product.get("description", ""),
                        "effect": effect_summary(product.get("effect")),
                    },
                    "materials": [{"item_id": mid,
                                   "name": get_item(mid)["name"],
                                   "needed": qty,
                                   "owned": inventory.get(mid, 0)}
                                  for mid, qty in recipe["materials"].items()],
                    "can_craft": color != "bloqueado" and all(
                        inventory.get(mid, 0) >= qty
                        for mid, qty in recipe["materials"].items()),
                })
        professions.append(entry)
    nodes = []
    for node in NODES.values():
        if node["profession"] not in mine:
            continue
        state = node_states.get(node["id"])
        charges = node["charges"] if not state else int(state["charges"])
        respawn_at = 0.0 if not state else float(state["respawn_at"])
        if charges <= 0 and now >= respawn_at:
            charges = node["charges"]
            respawn_at = 0.0
        seconds_to_respawn = (
            max(0, math.ceil(respawn_at - now))
            if charges <= 0 and respawn_at > now else 0)
        skill = int(mine[node["profession"]]["skill"])
        color = skill_color(skill, node["skill_required"])
        nodes.append({**node, "region_name": REGION_NAMES[node["region"]],
                      "charges_left": charges,
                      "seconds_to_respawn": seconds_to_respawn,
                      "respawn_minutes": (
                          max(1, math.ceil(seconds_to_respawn / 60))
                          if seconds_to_respawn else 0),
                      "color": color, "color_icon": COLOR_LABELS[color],
                      "available": charges > 0 and skill >= node["skill_required"],
                      "locked": skill < node["skill_required"],
                      "profession_name": PROFESSIONS[node["profession"]]["name"]})
    guide = []
    for tier, region in enumerate(REGIONS):
        beasts = []
        for enemy_id, spec in SKINNING_YIELDS.items():
            if spec["tier"] != tier or enemy_id not in ENEMIES:
                continue
            enemy = ENEMIES[enemy_id]
            primary = get_item(spec["primary"])
            beasts.append({
                "enemy_id": enemy_id, "name": enemy["name"],
                "icon": enemy.get("icon", ""), "level": int(enemy["level"]),
                "skill_required": skinning_required(int(enemy["level"]), tier),
                "resource": primary["name"], "rarity": primary["rarity"],
                "common": get_item(spec["common"])["name"],
                "rare": get_item(spec["rare"])["name"],
                "meat": spec["meat_chance"] > 0,
            })
        guide.append({"region": region, "region_name": REGION_NAMES[region],
                      "beasts": sorted(beasts, key=lambda b: b["level"])})
    pending_info = None
    if pending_skin:
        spec = SKINNING_YIELDS.get(str(pending_skin["enemy_id"]))
        enemy = ENEMIES.get(str(pending_skin["enemy_id"]), {})
        if spec and enemy:
            pending_info = {
                "enemy_name": enemy["name"],
                "resource": get_item(spec["primary"])["name"],
                "skill_required": skinning_required(
                    int(enemy["level"]), spec["tier"]),
            }
    return {"professions": professions, "nodes": nodes,
            "can_skin": bool(pending_skin and "desuello" in mine),
            "skinning_learned": "desuello" in mine,
            "skinning_pending": pending_info,
            "skinning_guide": guide,
            "active_buffs": active_buff_summary(db, character["id"]),
            "learn_cost": LEARN_COST}
