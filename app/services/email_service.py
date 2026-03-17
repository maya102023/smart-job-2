import os
import smtplib
from email.message import EmailMessage
import json
import urllib.request
import urllib.error


def send_verification_email(to_email: str, code: str) -> bool:
    """
    Send a simple verification-code email.

    Returns True on success, False if sending fails.

    Supported providers (checked in this order):

    1) SendGrid (recommended): requires SENDGRID_API_KEY and SENDGRID_FROM_EMAIL
    2) SMTP fallback: requires SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD
       and optional SMTP_FROM (fallbacks to SMTP_USER)

    Config can come from:
    - `app/email_config.py` (preferred for local dev)
    - environment variables

    SendGrid:
    - SENDGRID_API_KEY
    - SENDGRID_FROM_EMAIL

    SMTP:
    - SMTP_HOST
    - SMTP_PORT
    - SMTP_USER
    - SMTP_PASSWORD
    - SMTP_FROM
    """
    # Optional config module for local dev (kept out of git)
    cfg = None
    try:
        from app import email_config as cfg  # type: ignore
    except Exception:
        cfg = None

    def _get(name: str, default: str | None = None) -> str | None:
        if cfg is not None and hasattr(cfg, name):
            value = getattr(cfg, name)
            if value is None:
                return default
            return str(value)
        return os.getenv(name, default)

    # 1) SendGrid
    sendgrid_key = _get("SENDGRID_API_KEY")
    sendgrid_from = _get("SENDGRID_FROM_EMAIL")
    if sendgrid_key and sendgrid_from:
        payload = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": sendgrid_from},
            "subject": "Your employer signup verification code",
            "content": [
                {
                    "type": "text/plain",
                    "value": (
                        "Hello,\n\n"
                        f"Your verification code for creating an employer account is: {code}\n\n"
                        "If you did not request this, you can safely ignore this email.\n\n"
                        "Best regards,\nSmart Job Platform"
                    ),
                }
            ],
        }

        req = urllib.request.Request(
            "https://api.sendgrid.com/v3/mail/send",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {sendgrid_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                # SendGrid returns 202 Accepted on success
                return 200 <= resp.status < 300
        except urllib.error.HTTPError:
            return False
        except Exception:
            return False

    # 2) SMTP fallback
    host = _get("SMTP_HOST")
    port = int(_get("SMTP_PORT", "587") or "587")
    user = _get("SMTP_USER")
    password = _get("SMTP_PASSWORD")
    sender = _get("SMTP_FROM") or user

    if not host or not user or not password or not sender:
        # Missing configuration – treat as not configured
        return False

    msg = EmailMessage()
    msg["Subject"] = "Your employer signup verification code"
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(
        f"Hello,\n\nYour verification code for creating an employer account is: {code}\n\n"
        "If you did not request this, you can safely ignore this email.\n\n"
        "Best regards,\nSmart Job Platform"
    )

    try:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception:
        # In production you may want to log this exception.
        return False

