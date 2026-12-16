"""«Entrar con Google» (OAuth 2.0) para la app de GAME ANK.

Flujo de código en servidor con PKCE y ``state``: la app redirige a
Google, Google devuelve un código de un solo uso y el servidor lo canjea
por un ``id_token`` que se valida contra el endpoint ``tokeninfo`` de
Google (audiencia, emisor, caducidad y correo verificado). Así el Gmail
queda verificado por Google sin enviar correo, que es justo lo que
bloqueaba el registro mientras SMTP no está configurado en Render.

Activación (solo variables privadas de Render, nunca en el repo):
``GOOGLE_CLIENT_ID`` y ``GOOGLE_CLIENT_SECRET`` de una credencial OAuth
web de Google Cloud con URI de redirección
``https://game-ank.onrender.com/api/auth/google/callback``
(``GOOGLE_REDIRECT_URI`` permite cambiarla). Sin esas variables la vía
se anuncia como pendiente de conectar por el propietario.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import time
import urllib.parse
import urllib.request
from typing import Any

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
TOKENINFO_URL = "https://oauth2.googleapis.com/tokeninfo"
ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


class GoogleAuthError(Exception):
    """Fallo de Google que se puede enseñar al jugador tal cual."""


def client_id() -> str:
    return os.getenv("GOOGLE_CLIENT_ID", "").strip()


def _client_secret() -> str:
    return os.getenv("GOOGLE_CLIENT_SECRET", "").strip()


def configured() -> bool:
    return bool(client_id() and _client_secret())


def redirect_uri(request_scheme: str, request_host: str) -> str:
    override = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
    if override:
        return override
    return f"{request_scheme}://{request_host}/api/auth/google/callback"


def new_state() -> str:
    return secrets.token_urlsafe(32)


def new_verifier() -> str:
    return secrets.token_urlsafe(64)


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def authorize_url(uri: str, state: str, verifier: str) -> str:
    params = {
        "client_id": client_id(),
        "redirect_uri": uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "code_challenge": _challenge(verifier),
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"


def _post_form(url: str, data: dict[str, str]) -> dict[str, Any]:
    body = urllib.parse.urlencode(data).encode("utf-8")
    request = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_json(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def exchange_code(code: str, uri: str, verifier: str) -> dict[str, Any]:
    """Canjea el código y devuelve los datos verificados de Google.

    Devuelve ``{"email": ..., "sub": ...}`` solo si Google confirma que
    el correo está verificado y el token es para esta aplicación.
    """
    if not configured():
        raise GoogleAuthError(
            "Entrar con Google aún no está conectado. "
            "Falta que el propietario lo active.")
    try:
        tokens = _post_form(TOKEN_URL, {
            "code": code,
            "client_id": client_id(),
            "client_secret": _client_secret(),
            "redirect_uri": uri,
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        })
        id_token = str(tokens.get("id_token") or "")
        if not id_token:
            raise GoogleAuthError("Google no confirmó tu cuenta. "
                                  "Inténtalo de nuevo.")
        claims = _get_json(
            f"{TOKENINFO_URL}?{urllib.parse.urlencode({'id_token': id_token})}")
    except GoogleAuthError:
        raise
    except Exception:
        raise GoogleAuthError(
            "No se pudo hablar con Google ahora mismo. "
            "Revisa tu conexión e inténtalo de nuevo.")
    if claims.get("aud") != client_id() or claims.get("iss") not in ISSUERS:
        raise GoogleAuthError("Google no confirmó tu cuenta. "
                              "Inténtalo de nuevo.")
    try:
        expires = float(claims.get("exp") or 0)
    except (TypeError, ValueError):
        expires = 0
    if expires <= time.time():
        raise GoogleAuthError("La confirmación de Google caducó. "
                              "Inténtalo de nuevo.")
    email = str(claims.get("email") or "").strip().lower()
    verified = str(claims.get("email_verified")).lower() == "true"
    sub = str(claims.get("sub") or "").strip()
    if not email or not verified or not sub:
        raise GoogleAuthError(
            "Google no confirmó un Gmail verificado para esta cuenta.")
    return {"email": email, "sub": sub}
