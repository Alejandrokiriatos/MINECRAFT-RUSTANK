"""Envío de correo por SMTP configurado solo con variables de entorno.

Pensado para el Gmail del propietario con una contraseña de aplicación
(nunca su contraseña normal): ``SMTP_HOST=smtp.gmail.com``,
``SMTP_PORT=587``, ``SMTP_USER`` su correo, ``SMTP_PASSWORD`` la
contraseña de aplicación y ``SMTP_FROM`` opcional.

Si falta alguna variable obligatoria, ``smtp_configured()`` es False y el
registro por correo se anuncia «en preparación» sin romper la entrada
con código del bot. Nunca se registran credenciales ni códigos en logs.
"""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage


class MailNotConfigured(RuntimeError):
    pass


def smtp_settings() -> dict[str, str]:
    return {
        "host": os.getenv("SMTP_HOST", "").strip(),
        "port": os.getenv("SMTP_PORT", "587").strip() or "587",
        "user": os.getenv("SMTP_USER", "").strip(),
        "password": os.getenv("SMTP_PASSWORD", "").strip(),
        "from": os.getenv("SMTP_FROM", "").strip(),
    }


def smtp_configured() -> bool:
    settings = smtp_settings()
    return bool(settings["host"] and settings["user"] and settings["password"])


def send_email(to: str, subject: str, body: str) -> None:
    """Envía un correo de texto plano. Lanza MailNotConfigured si falta SMTP."""
    settings = smtp_settings()
    if not smtp_configured():
        raise MailNotConfigured("SMTP no configurado")
    try:
        port = int(settings["port"])
    except ValueError:
        port = 587
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings["from"] or settings["user"]
    message["To"] = to
    message.set_content(body)
    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(settings["host"], port, timeout=20,
                              context=context) as server:
            server.login(settings["user"], settings["password"])
            server.send_message(message)
    else:
        with smtplib.SMTP(settings["host"], port, timeout=20) as server:
            server.starttls(context=context)
            server.login(settings["user"], settings["password"])
            server.send_message(message)
