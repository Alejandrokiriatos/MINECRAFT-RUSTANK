"""Cinco técnicas activas provisionales por clase; el balance definitivo sigue pendiente."""
from __future__ import annotations

CLASS_ABILITIES = {
    "bastion": [
        {"id":"bastion_wallbreak","name":"Golpe de muralla","description":"Un impacto pesado que castiga la defensa del rival.","unlock_level":1,"multiplier":1.55,"heal":0,"shield":0,"pierce":0,"cooldown":3},
        {"id":"bastion_iron_guard","name":"Guardia férrea","description":"Golpeas sin descuidar la defensa; amortigua la respuesta enemiga.","unlock_level":5,"multiplier":1.25,"heal":0,"shield":7,"pierce":0,"cooldown":2},
        {"id":"bastion_breaker","name":"Martillo de ruptura","description":"Un golpe preparado para atravesar parte de la armadura.","unlock_level":10,"multiplier":1.75,"heal":0,"shield":0,"pierce":3,"cooldown":3},
        {"id":"bastion_challenge","name":"Desafío implacable","description":"Provoca al enemigo y resiste su contraataque.","unlock_level":20,"multiplier":1.50,"heal":0,"shield":11,"pierce":1,"cooldown":4},
        {"id":"bastion_last_wall","name":"Último baluarte","description":"Descarga toda tu fuerza mientras te cubres tras una guardia firme.","unlock_level":30,"multiplier":2.00,"heal":0,"shield":13,"pierce":2,"cooldown":5},
    ],
    "juramentado": [
        {"id":"juramentado_luminous_vow","name":"Voto luminoso","description":"Un golpe consagrado que restaura salud.","unlock_level":1,"multiplier":1.40,"heal":12,"shield":0,"pierce":0,"cooldown":3},
        {"id":"juramentado_oath_shield","name":"Escudo del juramento","description":"Una barrera breve protege al juramentado y restaura una pequeña cantidad de salud.","unlock_level":5,"multiplier":1.30,"heal":6,"shield":10,"pierce":0,"cooldown":3},
        {"id":"juramentado_sacred_edge","name":"Filo consagrado","description":"Una estocada de luz hiere y restaura parte de tu salud.","unlock_level":10,"multiplier":1.75,"heal":9,"shield":0,"pierce":1,"cooldown":3},
        {"id":"juramentado_penitent_flame","name":"Llama penitente","description":"Una llamarada sagrada que atraviesa la defensa y devuelve salud.","unlock_level":20,"multiplier":1.95,"heal":7,"shield":0,"pierce":3,"cooldown":4},
        {"id":"juramentado_last_promise","name":"Última promesa","description":"Un voto desesperado que hiere y devuelve salud.","unlock_level":30,"multiplier":1.95,"heal":21,"shield":5,"pierce":0,"cooldown":5},
    ],
    "rastreador": [
        {"id":"rastreador_precise_shot","name":"Disparo preciso","description":"Un proyectil que busca un punto débil.","unlock_level":1,"multiplier":1.70,"heal":0,"shield":0,"pierce":0,"cooldown":3},
        {"id":"rastreador_marked_prey","name":"Marca de presa","description":"Un disparo que ignora parte de la armadura.","unlock_level":5,"multiplier":1.40,"heal":0,"shield":0,"pierce":4,"cooldown":2},
        {"id":"rastreador_arrow_rain","name":"Lluvia de flechas","description":"Una descarga rápida de proyectiles.","unlock_level":10,"multiplier":1.70,"heal":0,"shield":0,"pierce":1,"cooldown":3},
        {"id":"rastreador_wire_trap","name":"Trampa de alambre","description":"Golpeas y preparas una defensa para el contraataque.","unlock_level":20,"multiplier":1.50,"heal":0,"shield":9,"pierce":0,"cooldown":4},
        {"id":"rastreador_horizon_arrow","name":"Flecha del horizonte","description":"Un disparo de largo alcance con gran penetración.","unlock_level":30,"multiplier":2.10,"heal":0,"shield":0,"pierce":5,"cooldown":5},
    ],
    "duelista": [
        {"id":"duelista_double_thrust","name":"Estocada doble","description":"Dos cortes veloces encadenados en un solo movimiento.","unlock_level":1,"multiplier":1.60,"heal":0,"shield":0,"pierce":0,"cooldown":3},
        {"id":"duelista_quick_feint","name":"Finta veloz","description":"Un ataque corto acompañado de un movimiento evasivo.","unlock_level":5,"multiplier":1.30,"heal":0,"shield":7,"pierce":0,"cooldown":2},
        {"id":"duelista_cross_cut","name":"Corte cruzado","description":"Un tajo que busca los huecos de la armadura.","unlock_level":10,"multiplier":1.70,"heal":0,"shield":0,"pierce":2,"cooldown":3},
        {"id":"duelista_steel_dance","name":"Danza de acero","description":"Una secuencia de movimientos ofensivos y defensivos.","unlock_level":20,"multiplier":1.85,"heal":0,"shield":5,"pierce":0,"cooldown":4},
        {"id":"duelista_clean_execution","name":"Ejecución precisa","description":"Una técnica de cierre que concentra toda la fuerza del duelista.","unlock_level":30,"multiplier":2.15,"heal":0,"shield":0,"pierce":3,"cooldown":5},
    ],
    "luminar": [
        {"id":"luminar_restoring_light","name":"Luz restauradora","description":"Una luz que hiere y restaura salud.","unlock_level":1,"multiplier":1.20,"heal":18,"shield":0,"pierce":0,"cooldown":3},
        {"id":"luminar_serene_ray","name":"Rayo sereno","description":"Un rayo controlado que devuelve algo de salud.","unlock_level":5,"multiplier":1.45,"heal":8,"shield":0,"pierce":0,"cooldown":2},
        {"id":"luminar_guardian_circle","name":"Círculo protector","description":"Una descarga moderada que hiere, crea protección y restaura salud.","unlock_level":10,"multiplier":1.35,"heal":10,"shield":7,"pierce":0,"cooldown":3},
        {"id":"luminar_solar_lance","name":"Lanza solar","description":"Una lanza de luz concentrada contra un único objetivo.","unlock_level":20,"multiplier":1.90,"heal":0,"shield":0,"pierce":2,"cooldown":4},
        {"id":"luminar_second_dawn","name":"Segundo amanecer","description":"Un estallido que hiere y restaura una gran cantidad de salud.","unlock_level":30,"multiplier":1.70,"heal":25,"shield":4,"pierce":0,"cooldown":5},
    ],
    "tempestario": [
        {"id":"tempestario_storm_bolt","name":"Descarga tempestuosa","description":"Una descarga elemental de energía.","unlock_level":1,"multiplier":1.65,"heal":0,"shield":0,"pierce":0,"cooldown":3},
        {"id":"tempestario_wind_veil","name":"Velo de viento","description":"Una ráfaga ofensiva te cubre frente al siguiente golpe.","unlock_level":5,"multiplier":1.30,"heal":0,"shield":8,"pierce":0,"cooldown":2},
        {"id":"tempestario_chain_lightning","name":"Relámpago encadenado","description":"Una descarga que atraviesa parte de la defensa.","unlock_level":10,"multiplier":1.75,"heal":0,"shield":0,"pierce":2,"cooldown":3},
        {"id":"tempestario_focused_storm","name":"Tormenta concentrada","description":"Una corriente compacta de gran potencia.","unlock_level":20,"multiplier":1.95,"heal":0,"shield":0,"pierce":2,"cooldown":4},
        {"id":"tempestario_stormheart","name":"Corazón de la tempestad","description":"Liberas una tormenta alrededor de un único objetivo.","unlock_level":30,"multiplier":2.20,"heal":0,"shield":3,"pierce":3,"cooldown":5},
    ],
    "arcanista": [
        {"id":"arcanista_arcane_lance","name":"Lanza arcana","description":"Un proyectil de energía concentrada.","unlock_level":1,"multiplier":1.75,"heal":0,"shield":0,"pierce":0,"cooldown":3},
        {"id":"arcanista_prism_guard","name":"Prisma defensivo","description":"Un prisma desvía parte del siguiente impacto.","unlock_level":5,"multiplier":1.25,"heal":0,"shield":9,"pierce":0,"cooldown":2},
        {"id":"arcanista_astral_breach","name":"Ruptura astral","description":"Una grieta de energía atraviesa la armadura.","unlock_level":10,"multiplier":1.85,"heal":0,"shield":0,"pierce":3,"cooldown":3},
        {"id":"arcanista_singularity","name":"Singularidad","description":"Concentra energía en un punto para causar un impacto intenso.","unlock_level":20,"multiplier":2.00,"heal":0,"shield":0,"pierce":2,"cooldown":4},
        {"id":"arcanista_primordial_collapse","name":"Colapso primordial","description":"Una descarga arcana de gran potencia y penetración.","unlock_level":30,"multiplier":2.25,"heal":0,"shield":0,"pierce":4,"cooldown":5},
    ],
    "vinculador": [
        {"id":"vinculador_life_drain","name":"Drenaje vital","description":"Un vínculo que absorbe parte de la fuerza enemiga y la convierte en salud.","unlock_level":1,"multiplier":1.35,"heal":12,"shield":0,"pierce":0,"cooldown":3},
        {"id":"vinculador_pain_link","name":"Vínculo de dolor","description":"Comparte el daño, te protege durante el intercambio y restaura salud.","unlock_level":5,"multiplier":1.50,"heal":5,"shield":4,"pierce":0,"cooldown":2},
        {"id":"vinculador_life_transfer","name":"Transferencia vital","description":"Convierte una parte del vínculo en salud para recuperar fuerzas.","unlock_level":10,"multiplier":1.40,"heal":17,"shield":0,"pierce":0,"cooldown":3},
        {"id":"vinculador_fate_knot","name":"Nudo del destino","description":"Un lazo arcano que perfora la defensa del objetivo y restaura algo de salud.","unlock_level":20,"multiplier":1.85,"heal":8,"shield":0,"pierce":2,"cooldown":4},
        {"id":"vinculador_devouring_pact","name":"Pacto devorador","description":"Un pacto intenso que hiere y restaura salud.","unlock_level":30,"multiplier":2.05,"heal":18,"shield":0,"pierce":1,"cooldown":5},
    ],
    "guardaverde": [
        {"id":"guardaverde_living_root","name":"Raíz viviente","description":"Raíces que dañan al enemigo y devuelven salud.","unlock_level":1,"multiplier":1.25,"heal":16,"shield":0,"pierce":0,"cooldown":3},
        {"id":"guardaverde_thorn_guard","name":"Espinas guardianas","description":"Espinas que hieren y protegen frente al contraataque.","unlock_level":5,"multiplier":1.45,"heal":0,"shield":7,"pierce":0,"cooldown":2},
        {"id":"guardaverde_healing_bloom","name":"Brote curativo","description":"Una floración que hiere poco y restaura una gran cantidad de salud.","unlock_level":10,"multiplier":1.20,"heal":22,"shield":0,"pierce":0,"cooldown":3},
        {"id":"guardaverde_feral_vine","name":"Enredadera feroz","description":"Una enredadera que atraviesa parte de la defensa.","unlock_level":20,"multiplier":1.85,"heal":0,"shield":0,"pierce":2,"cooldown":4},
        {"id":"guardaverde_forest_heart","name":"Corazón del bosque","description":"La fuerza del bosque hiere y recupera salud.","unlock_level":30,"multiplier":1.80,"heal":24,"shield":5,"pierce":0,"cooldown":5},
    ],
    "sepulcral": [
        {"id":"sepulcral_threshold_touch","name":"Toque del umbral","description":"Un toque frío que roba aliento al objetivo y recupera salud para el sepulcral.","unlock_level":1,"multiplier":1.45,"heal":10,"shield":0,"pierce":0,"cooldown":3},
        {"id":"sepulcral_funeral_shroud","name":"Manto funerario","description":"Una bruma oscura que reduce el daño recibido.","unlock_level":5,"multiplier":1.35,"heal":0,"shield":8,"pierce":0,"cooldown":2},
        {"id":"sepulcral_spectral_spear","name":"Lanza espectral","description":"Un arma de sombra que atraviesa la guardia enemiga.","unlock_level":10,"multiplier":1.75,"heal":0,"shield":0,"pierce":2,"cooldown":3},
        {"id":"sepulcral_echo_fallen","name":"Eco de los caídos","description":"Energía de los antiguos que hiere y restaura salud.","unlock_level":20,"multiplier":1.90,"heal":11,"shield":0,"pierce":1,"cooldown":4},
        {"id":"sepulcral_threshold_judgement","name":"Juicio del umbral","description":"Un golpe definitivo alimentado por la energía del umbral que devuelve salud.","unlock_level":30,"multiplier":2.15,"heal":13,"shield":0,"pierce":3,"cooldown":5},
    ],
}


def get_class_abilities(class_id: str, character_level: int | None = None) -> list[dict]:
    abilities = CLASS_ABILITIES.get(class_id, CLASS_ABILITIES["bastion"])
    if character_level is None:
        return [dict(ability) for ability in abilities]
    return [dict(ability) for ability in abilities if ability["unlock_level"] <= character_level]


def get_locked_class_abilities(class_id: str, character_level: int) -> list[dict]:
    abilities = CLASS_ABILITIES.get(class_id, CLASS_ABILITIES["bastion"])
    return [dict(ability) for ability in abilities if ability["unlock_level"] > character_level]
