"""Thin Telegram Bot API client (plain httpx). Plain text only (no parse_mode), inline keyboards only.
Never raises on network or API trouble: every call returns a TgResult. Never logs URLs (they contain the token)
or response texts (they may echo personal data)."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

import httpx

logging.getLogger("httpx").setLevel(logging.WARNING)  # httpx INFO lines print the request URL = the bot token
logging.getLogger("httpcore").setLevel(logging.WARNING)

TIMEOUT_S = 5.0
API_BASE = "https://api.telegram.org"
Keyboard = list[list[dict[str, str]]]


@dataclass
class TgResult:
    ok: bool
    message_id: Optional[int] = None
    blocked: bool = False
    retry_after: Optional[int] = None
    error: Optional[str] = None  # short code ('network', 'http_500', 'bad_request'), never the response text


class TelegramClient:
    def __init__(self, token: str, http: Optional[httpx.AsyncClient] = None):
        self._token = token
        self._http = http or httpx.AsyncClient(timeout=TIMEOUT_S)

    def __repr__(self) -> str:
        return "TelegramClient(***)"

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _call(self, method: str, payload: dict[str, Any]) -> tuple[TgResult, Any]:
        try:
            resp = await self._http.post(f"{API_BASE}/bot{self._token}/{method}", json=payload, timeout=TIMEOUT_S)
        except httpx.HTTPError:
            return TgResult(ok=False, error="network"), None
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        if resp.status_code == 200 and data.get("ok"):
            return TgResult(ok=True), data.get("result")
        if resp.status_code == 403:
            return TgResult(ok=False, blocked=True, error="blocked"), None
        if resp.status_code == 429:
            params = data.get("parameters") if isinstance(data.get("parameters"), dict) else {}
            retry = params.get("retry_after")
            return TgResult(ok=False, retry_after=int(retry) if isinstance(retry, int) else 30,
                            error="rate_limited"), None
        if resp.status_code == 400:
            if "message is not modified" in str(data.get("description", "")):
                return TgResult(ok=True), None
            return TgResult(ok=False, error="bad_request"), None
        return TgResult(ok=False, error=f"http_{resp.status_code}"), None

    @staticmethod
    def _markup(keyboard: Optional[Keyboard]) -> dict[str, Any]:
        return {"reply_markup": {"inline_keyboard": keyboard}} if keyboard is not None else {}

    async def send_message(self, chat_id: int, text: str, keyboard: Optional[Keyboard] = None) -> TgResult:
        res, result = await self._call("sendMessage", {"chat_id": chat_id, "text": text,
                                                       "link_preview_options": {"is_disabled": True},
                                                       **self._markup(keyboard)})
        if res.ok and isinstance(result, dict) and isinstance(result.get("message_id"), int):
            res.message_id = result["message_id"]
        return res

    async def edit_message_text(self, chat_id: int, message_id: int, text: str,
                                keyboard: Optional[Keyboard] = None) -> TgResult:
        res, _ = await self._call("editMessageText", {"chat_id": chat_id, "message_id": message_id, "text": text,
                                                      "link_preview_options": {"is_disabled": True},
                                                      **self._markup(keyboard if keyboard is not None else [])})
        return res

    async def answer_callback_query(self, callback_id: str, text: Optional[str] = None) -> TgResult:
        payload: dict[str, Any] = {"callback_query_id": callback_id}
        if text:
            payload["text"] = text
        res, _ = await self._call("answerCallbackQuery", payload)
        return res

    async def set_webhook(self, url: str, secret: str) -> TgResult:
        res, _ = await self._call("setWebhook", {"url": url, "secret_token": secret,
                                                 "allowed_updates": ["message", "callback_query"],
                                                 "drop_pending_updates": False})
        return res
