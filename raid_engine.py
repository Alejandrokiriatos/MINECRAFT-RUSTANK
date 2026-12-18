"""Motor determinista de bandas de diez jugadores.

Los encuentros usan fases, daño de banda, intercambio de amenaza, adds y
comprobaciones separadas de sanación al tanque y sanación de banda.
"""
from __future__ import annotations

import random
from typing import Any

from combat_engine import player_profile, mitigate_incoming_damage
from game_data import get_class_group_roles
from item_data import get_item
from raid_data import (
    RAIDS, RAID_PARTY_SIZE, RAID_REQUIRED_TANKS, RAID_REQUIRED_HEALERS,
    RAID_REQUIRED_DPS, RAID_REQUIRED_GEAR_PIECES, RAID_MAX_ROUNDS_PER_BOSS,
)

RARITY_SCORE = {"common": 0, "uncommon": 1, "rare": 2, "epic": 3, "legendary": 4}


def _validate_composition(members: list[dict]) -> dict[str, int]:
    if len(members) != RAID_PARTY_SIZE:
        raise ValueError(f"La banda necesita exactamente {RAID_PARTY_SIZE} jugadores.")
    counts = {role: sum(m["role"] == role for m in members)
              for role in ("tank", "healer", "damage", "support")}
    if counts["tank"] < RAID_REQUIRED_TANKS:
        raise ValueError("La banda necesita dos tanques: uno principal y otro secundario.")
    if counts["healer"] < RAID_REQUIRED_HEALERS:
        raise ValueError("La banda necesita dos sanadores especializados.")
    if counts["damage"] < RAID_REQUIRED_DPS:
        raise ValueError("La banda necesita al menos cuatro DPS para superar los encuentros.")
    tanks = {m.get("tank_assignment") for m in members if m["role"] == "tank"}
    if not {"main", "off"}.issubset(tanks):
        raise ValueError("Asigna un tanque principal y un tanque secundario.")
    healing = {m.get("healing_assignment") for m in members if m["role"] == "healer"}
    if not {"tank", "raid"}.issubset(healing):
        raise ValueError("Asigna un sanador dedicado al tanque y otro a curar la banda.")
    return counts


def _check_gear(db: Any, character_id: int, raid: dict) -> dict:
    equipped = db.get_equipment(character_id)
    eligible = []
    slots = set()
    for row in equipped:
        item = get_item(row["item_id"])
        if not item:
            continue
        tier = max(int(item.get("normal_dungeon_tier", 0)),
                   int(item.get("raid_tier", 0)))
        if (tier >= int(raid["minimum_gear_tier"])
                and int(item["level"]) >= int(raid["minimum_gear_level"])
                and RARITY_SCORE.get(item["rarity"], 0) >= RARITY_SCORE["rare"]):
            eligible.append(item)
            slots.add(str(item["slot"]))
    if len(eligible) < int(raid.get("minimum_gear_pieces", RAID_REQUIRED_GEAR_PIECES)):
        raise ValueError(
            f"{db.get_character(character_id, _owner_for_character(db, character_id))['name']} "
            f"necesita {raid['minimum_gear_pieces']} piezas de mazmorra normal de nivel "
            f"{raid['minimum_gear_level']} o superior (tiene {len(eligible)})."
        )
    return {"pieces": len(eligible), "slots": sorted(slots)}


def _owner_for_character(db: Any, character_id: int) -> int:
    with db.connection() as conn:
        row = conn.execute("SELECT telegram_id FROM characters WHERE id=?",
                           (character_id,)).fetchone()
    return int(row["telegram_id"]) if row else 0


def _healing_amount(profile: dict) -> int:
    abilities = [a for a in profile.get("abilities", []) if int(a.get("heal", 0)) > 0]
    skill = profile.get("skill", {})
    candidates = [int(a.get("heal", 0)) for a in abilities]
    if int(skill.get("heal", 0)) > 0:
        candidates.append(int(skill["heal"]))
    if not candidates:
        return 0
    effects = profile.get("talent_effects", {})
    racial = profile.get("racial_effects", {})
    # La curación escala con la salud máxima para que los sanadores sigan
    # siendo útiles en los tramos 25–40, no solo en el primer nivel.
    base = max(max(candidates), int(int(profile.get("max_hp", 0)) * 0.08))
    bonus = (1 + float(effects.get("healing_pct", 0))
             + float(racial.get("healing_bonus_pct", 0))
             + float(profile.get("expedition_healing_pct", 0)))
    return max(1, int(base * bonus + float(effects.get("healing_flat", 0))))


def simulate_raid(db: Any, character_ids: list[int], raid_id: str,
                  seed: int = 0) -> dict:
    if raid_id not in RAIDS:
        raise ValueError("Esa banda no existe.")
    ids = [int(value) for value in character_ids]
    if len(ids) != RAID_PARTY_SIZE or len(set(ids)) != RAID_PARTY_SIZE:
        raise ValueError("La banda necesita diez personajes distintos.")
    raid = RAIDS[raid_id]
    with db.connection() as conn:
        chars = {int(row["id"]): dict(row) for row in conn.execute(
            f"SELECT * FROM characters WHERE id IN ({','.join('?' for _ in ids)})", ids
        ).fetchall()}
        roles = {int(row["character_id"]): dict(row) for row in conn.execute(
            f"""SELECT character_id,role,healing_assignment,tank_assignment
                FROM game_raid_members WHERE raid_group_id=(
                    SELECT raid_group_id FROM game_raid_members
                    WHERE character_id=? LIMIT 1
                ) AND character_id IN ({','.join('?' for _ in ids)})""",
            [ids[0], *ids],
        ).fetchall()}
    if len({int(char["telegram_id"]) for char in chars.values()}) != RAID_PARTY_SIZE:
        raise ValueError("La banda necesita diez cuentas de jugador diferentes.")
    members = []
    for cid in ids:
        char = chars.get(cid)
        role_row = roles.get(cid)
        if not char or not role_row:
            raise ValueError("No se pudieron cargar los diez integrantes de la banda.")
        level = int(char["level"])
        if not int(raid["min_level"]) <= level <= int(raid["max_level"]):
            raise ValueError(
                f"{char['name']} debe estar entre los niveles {raid['min_level']} y {raid['max_level']}."
            )
        role = str(role_row["role"])
        if role not in get_class_group_roles(char["class_id"]):
            raise ValueError(f"La clase de {char['name']} no puede cumplir el rol asignado.")
        gear = _check_gear(db, cid, raid)
        stats = db.get_character_stats(cid)
        if not stats or int(stats["hp"]) <= 0:
            raise ValueError(f"{char['name']} necesita recuperar salud antes de entrar.")
        profile = player_profile(db, char, stats)
        heal = _healing_amount(profile) if role == "healer" else 0
        if role == "healer" and heal <= 0:
            raise ValueError(f"{char['name']} no tiene una habilidad de curación equipada/desbloqueada.")
        members.append({
            "character_id": cid, "name": char["name"], "role": role,
            "healing_assignment": role_row["healing_assignment"],
            "tank_assignment": role_row["tank_assignment"],
            "hp": int(stats["hp"]), "max_hp": int(profile["max_hp"]),
            "profile": profile, "heal_power": heal, "gear": gear,
            "damage_done": 0, "healing_done": 0, "knocked_out": False,
        })
    role_counts = _validate_composition(members)
    rng = random.Random(int(seed))
    encounter_reports = []
    success = True
    for boss in raid["bosses"]:
        boss_hp = int(boss["hp"])
        initial_hp = boss_hp
        rounds = 0
        phase_names = []
        while boss_hp > 0 and rounds < RAID_MAX_ROUNDS_PER_BOSS:
            rounds += 1
            alive = [m for m in members if m["hp"] > 0]
            tanks_alive = [m for m in alive if m["role"] == "tank"]
            if len(tanks_alive) < 1 or len(alive) < 6:
                success = False
                break
            phase = next((p for p in reversed(boss["phases"])
                          if boss_hp <= initial_hp * float(p["at"])), None)
            phase_damage = int(phase.get("raid_damage", 0)) if phase else 0
            phase_changed = bool(phase and phase["name"] not in phase_names)
            if phase_changed:
                phase_names.append(phase["name"])
            # Ataque sostenido: los DPS llevan el peso; tanques y sanadores
            # contribuyen sin abandonar su función principal.
            damage = 0
            for member in alive:
                role_factor = {"tank": 0.48, "healer": 0.28,
                               "damage": 1.0, "support": 0.62}[member["role"]]
                attack = int(member["profile"]["attack"])
                damage += max(1, int(attack * role_factor * rng.uniform(0.88, 1.12)))
            if boss["mechanic"] == "adds" and rounds % 4 == 0:
                damage = int(damage * 0.82)
            if boss["mechanic"] == "mirror" and rounds % 4 == 0:
                reflect = rng.choice(alive)
                reflect["hp"] = max(0, reflect["hp"] - int(boss["special_damage"] * 0.65))
            boss_hp = max(0, boss_hp - max(1, damage - int(boss["defense"])))
            for member in alive:
                member["damage_done"] += max(1, int(damage / max(1, len(alive))))
            if boss_hp <= 0:
                break
            # Cambio de amenaza: el principal recibe el golpe y el secundario
            # cubre el intercambio durante las rondas pares.
            main = next((m for m in tanks_alive if m["tank_assignment"] == "main"), tanks_alive[0])
            off = next((m for m in tanks_alive if m["tank_assignment"] == "off"), tanks_alive[-1])
            target = main if (rounds % 4) < 3 else off
            enrage = 1.45 if rounds >= int(boss["enrage_round"]) else 1.0
            tank_factor = 1.22 if boss["mechanic"] == "blood" else 1.0
            tank_raw = int(boss["attack"] * tank_factor * enrage * rng.uniform(0.88, 1.12))
            tank_hit = max(1, mitigate_incoming_damage(tank_raw, int(target["profile"]["defense"])))
            target["hp"] = max(0, target["hp"] - tank_hit)
            raid_pulse = (rounds % 3 == 0 or rounds % int(boss["special_every"]) == 0
                          or phase_changed or (boss["mechanic"] == "frost" and rounds % 4 == 0)
                          or (boss["mechanic"] == "tide" and phase and rounds % 2 == 0))
            if raid_pulse:
                pulse = int((int(boss["raid_damage"]) + phase_damage) * enrage)
                if boss["mechanic"] == "frost":
                    pulse = int(pulse * 1.20)
                if boss["mechanic"] == "tide" and phase:
                    pulse = int(pulse * 1.25)
                if boss["mechanic"] == "plague":
                    marked = rng.choice(alive)
                    marked["hp"] = max(0, marked["hp"] - int(pulse * 1.5))
                if boss["mechanic"] == "soul" and phase_changed:
                    pulse = int(pulse * 1.35)
                if boss["mechanic"] == "adds" and rounds % 4 == 0:
                    pulse = int(pulse * 1.30)
                for member in alive:
                    raw = pulse
                    if member["role"] == "tank":
                        raw = int(raw * 0.65)
                    hit = max(1, mitigate_incoming_damage(raw, int(member["profile"]["defense"])))
                    member["hp"] = max(0, member["hp"] - hit)
            # Un sanador dedica toda su potencia al tanque con peor salud;
            # el sanador de banda aplica una cura distribuida a los aliados.
            for healer in [m for m in members if m["role"] == "healer" and m["hp"] > 0]:
                if healer["healing_assignment"] == "tank":
                    candidates = [m for m in members if m["role"] == "tank" and m["hp"] > 0]
                    if not candidates:
                        continue
                    target_ally = min(candidates, key=lambda m: m["hp"] / max(1, m["max_hp"]))
                    amount = min(max(0, target_ally["max_hp"] - target_ally["hp"]),
                                 healer["heal_power"])
                    target_ally["hp"] += amount
                    healer["healing_done"] += amount
                else:
                    candidates = [m for m in members if m["hp"] > 0]
                    if not candidates:
                        continue
                    per_target = max(1, int(healer["heal_power"] * 0.32))
                    for target_ally in candidates:
                        amount = min(max(0, target_ally["max_hp"] - target_ally["hp"]),
                                     per_target)
                        target_ally["hp"] += amount
                        healer["healing_done"] += amount
            for member in members:
                if member["hp"] <= 0:
                    member["knocked_out"] = True
        if boss_hp > 0:
            success = False
        encounter_reports.append({
            "boss_id": boss["id"], "boss_name": boss["name"],
            "outcome": "won" if boss_hp <= 0 else "failed",
            "rounds": rounds, "phases": phase_names,
            "hp_percent_remaining": max(0, int(boss_hp * 100 / max(1, initial_hp))),
        })
        if not success:
            break
    rewards = []
    for member in members:
        item_id = None
        if success:
            equipped = {row["slot"]: row["item_id"] for row in db.get_equipment(member["character_id"])}
            options = []
            for candidate in raid["gear_items"]:
                item = get_item(candidate)
                current = get_item(equipped.get(item["slot"], "")) if equipped.get(item["slot"]) else None
                current_level = int(current["level"]) if current else 0
                options.append((current_level, candidate))
            weakest_level = min(entry[0] for entry in options)
            weakest_slots = [entry[1] for entry in options if entry[0] == weakest_level]
            item_id = rng.choice(weakest_slots)
        rewards.append({
            "character_id": member["character_id"], "role": member["role"],
            "hp_remaining": max(0, int(member["hp"])),
            "xp": int(raid["xp_reward"]) if success else 0,
            "gold": 0, "item_id": item_id,
            "damage_done": int(member["damage_done"]),
            "healing_done": int(member["healing_done"]),
        })
    return {
        "raid_id": raid_id, "raid_name": raid["name"], "success": success,
        "party_size": len(members), "party_roles": role_counts,
        "encounters": encounter_reports, "rewards": rewards,
        "composition": {
            "tanks": role_counts["tank"], "healers": role_counts["healer"],
            "damage": role_counts["damage"],
        },
    }
