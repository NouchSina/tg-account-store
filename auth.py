# d:\tool reg\tg_account_store\auth.py
import hashlib
import hmac
import json
import time
from typing import Any
from urllib.parse import parse_qsl

from fastapi import Header, HTTPException, status

import config


def verify_telegram_init_data(init_data: str, bot_token: str, max_age_sec: int = 86400) -> dict[str, Any]:
    """
    Validate Telegram WebApp initData per official specification:
    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if not init_data:
        raise ValueError("Missing initData")

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise ValueError("Missing hash in initData")

    auth_date_str = pairs.get("auth_date", "0")
    if auth_date_str.isdigit():
        auth_date = int(auth_date_str)
        if max_age_sec > 0 and (time.time() - auth_date) > max_age_sec:
            raise ValueError("initData expired")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    computed_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        raise ValueError("Invalid initData signature")

    user_raw = pairs.get("user")
    if not user_raw:
        raise ValueError("Missing user payload in initData")

    user = json.loads(user_raw)
    return {
        "tg_id": int(user["id"]),
        "username": user.get("username") or "",
        "first_name": user.get("first_name") or "",
        "last_name": user.get("last_name") or "",
        "photo_url": user.get("photo_url") or "",
        "language_code": user.get("language_code") or "km",
    }


def get_current_tg_user(
    x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
    x_dev_user_id: str | None = Header(default=None, alias="X-Dev-User-Id"),
) -> dict[str, Any]:
    """
    FastAPI dependency to extract and authenticate Telegram Mini App user.
    Uses real HMAC verification when BOT_TOKEN and initData are present.
    Falls back to DEV_MODE demo user when DEV_MODE=true and running locally in browser.
    """
    if x_telegram_init_data and config.BOT_TOKEN:
        try:
            return verify_telegram_init_data(x_telegram_init_data, config.BOT_TOKEN)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Telegram auth failed: {exc}",
            )

    if config.DEV_MODE:
        dev_id = 100001
        if x_dev_user_id and x_dev_user_id.isdigit():
            dev_id = int(x_dev_user_id)
        return {
            "tg_id": dev_id,
            "username": "demo_admin" if dev_id in config.ADMIN_IDS else f"user_{dev_id}",
            "first_name": "Admin" if dev_id in config.ADMIN_IDS else "Customer",
            "last_name": "Preview",
            "photo_url": "",
            "language_code": "km",
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized: open this app inside Telegram",
    )


def require_admin(tg_user: dict[str, Any]) -> dict[str, Any]:
    if int(tg_user["tg_id"]) not in config.ADMIN_IDS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return tg_user
