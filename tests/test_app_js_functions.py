"""Regresión: ninguna vista de la app puede llamar a una función inexistente.

El propietario detectó en producción «loadAccount is not defined» al
registrarse/entrar: la paginación (PR #53) borró la definición de
loadAccount pero dejó sus llamadas. Esta prueba caza ese error sin
necesitar un navegador.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_JS = (ROOT / "web_static" / "app.js").read_text(encoding="utf-8")
SW_JS = (ROOT / "web_static" / "sw.js").read_text(encoding="utf-8")

BUILTIN = {
    "if", "for", "while", "switch", "catch", "return", "async", "await",
    "Number", "String", "Boolean", "Array", "Object", "Map", "Set",
    "JSON", "Promise", "Error", "Date", "Math", "URLSearchParams",
    "setTimeout", "clearTimeout", "setInterval", "clearInterval",
    "fetch", "alert", "confirm", "prompt", "parseInt", "parseFloat",
    "isNaN", "encodeURIComponent", "decodeURIComponent",
}


def _defined_names(js: str) -> set[str]:
    names = set(re.findall(r"(?:async\s+)?function\s+(\w+)", js))
    names |= set(re.findall(r"window\.(\w+)\s*=", js))
    names |= set(re.findall(r"(?:const|let|var)\s+(\w+)\s*=", js))
    # Parámetros de funciones y flechas: function f(a, b), (a, b) =>, a =>
    for params in re.findall(r"function\s+\w+\s*\(([^)]*)\)", js):
        names |= {x.strip().split("=")[0].strip() for x in params.split(",") if x.strip()}
    for params in re.findall(r"\(([^()]*)\)\s*=>", js):
        names |= {x.strip().split("=")[0].strip() for x in params.split(",")
                  if re.fullmatch(r"[A-Za-z_]\w*", x.strip().split("=")[0].strip())}
    names |= set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*=>", js))
    # Parámetros y variables locales simples (const { a, b } = ...).
    for group in re.findall(r"const\s*\{([^}]+)\}\s*=", js):
        names |= {part.strip().split(":")[0].strip() for part in group.split(",")}
    return names


def _strip_strings_and_comments(js: str) -> str:
    """Quita cadenas, plantillas y comentarios dejando el código.

    Las expresiones ${...} de las plantillas se conservan porque ahí
    sí hay llamadas reales; el texto en español queda fuera.
    """
    out, i, n = [], 0, len(js)
    # Pila: "code" o ("template", profundidad de llaves dentro de ${})
    stack = ["code"]
    while i < n:
        ch = js[i]
        top = stack[-1]
        if top == "template":
            if js[i] == "\\":
                i += 2
            elif ch == "`":
                stack.pop()
                out.append("``")
                i += 1
            elif js.startswith("${", i):
                stack.append(["expr", 1])
                out.append(" ${ ")
                i += 2
            else:
                i += 1
            continue
        # Código (nivel superior o dentro de ${}).
        if js.startswith("//", i):
            j = js.find("\n", i)
            i = n if j == -1 else j
        elif js.startswith("/*", i):
            i = js.find("*/", i) + 2
        elif ch == "/" and ("".join(out).rstrip()[-1:] in "(,=!?:;{|[&"
                             or "".join(out).rstrip().endswith("return")):
            i += 1
            in_class = False
            while i < n:
                if js[i] == "\\":
                    i += 2
                    continue
                if js[i] == "[":
                    in_class = True
                elif js[i] == "]":
                    in_class = False
                elif js[i] == "/" and not in_class:
                    i += 1
                    break
                i += 1
            while i < n and js[i].isalpha():
                i += 1
            out.append("/x/")
        elif ch in "\"'":
            i += 1
            while i < n and js[i] != ch:
                i += 2 if js[i] == "\\" else 1
            i += 1
            out.append('""')
        elif ch == "`":
            stack.append("template")
            i += 1
        elif isinstance(top, list) and ch == "{":
            top[1] += 1
            out.append(ch)
            i += 1
        elif isinstance(top, list) and ch == "}":
            top[1] -= 1
            if top[1] == 0:
                stack.pop()
            out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def test_every_called_function_exists():
    js = _strip_strings_and_comments(APP_JS)
    called = set(re.findall(r"(?<![\w.])([A-Za-z_]\w*)\s*\(", js))
    missing = called - _defined_names(APP_JS) - BUILTIN
    assert not missing, f"Funciones llamadas sin definir en app.js: {sorted(missing)}"


def test_load_account_is_defined_and_used_by_access_views():
    assert "async function loadAccount()" in APP_JS
    assert 'api("/api/me")' in APP_JS
    # Entrar y registrarse pasan por enterApp -> loadAccount.
    assert APP_JS.count("await enterApp()") >= 2


def test_technical_errors_never_reach_the_player():
    assert "function friendlyError(err)" in APP_JS
    assert "is not defined" in APP_JS  # el filtro que lo traduce
    assert "toast(err.message)" not in APP_JS
    assert "authNotice = err.message" not in APP_JS


def test_service_worker_cache_is_versioned():
    assert re.search(r'const CACHE = "game-ank-shell-v\d+"', SW_JS)



def test_combat_interface_exposes_defense_and_landscape_controls():
    css = (ROOT / "web_static" / "app.css").read_text(encoding="utf-8")
    assert "fightAction('defend')" in APP_JS
    assert 'body[data-page="combate"]' in css
    assert "@media(orientation:landscape)" in css
    assert "game-ank-shell-v19" in SW_JS
