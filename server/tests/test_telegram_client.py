"""Bot API client: plain httpx, typed results, 403 = blocked, 429 = retry later, never raises on network trouble."""
import json

import httpx

from jaxa_api.services.telegram import TelegramClient

TOKEN = "123:TEST-TOKEN"


def client_with(handler) -> tuple[TelegramClient, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def wrapped(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    http = httpx.AsyncClient(transport=httpx.MockTransport(wrapped))
    return TelegramClient(TOKEN, http=http), seen


def ok(result) -> httpx.Response:
    return httpx.Response(200, json={"ok": True, "result": result})


async def test_send_ok_returns_message_id():
    tg, seen = client_with(lambda r: ok({"message_id": 77}))
    res = await tg.send_message(5, "Salom", [[{"text": "A", "callback_data": "o:1:open"}]])
    assert res.ok and res.message_id == 77
    body = json.loads(seen[0].content)
    assert seen[0].url.path == f"/bot{TOKEN}/sendMessage"
    assert body["chat_id"] == 5 and body["text"] == "Salom"
    assert body["reply_markup"] == {"inline_keyboard": [[{"text": "A", "callback_data": "o:1:open"}]]}


async def test_no_parse_mode_sent():
    tg, seen = client_with(lambda r: ok({"message_id": 1}))
    await tg.send_message(5, "<b>x</b>")
    await tg.edit_message_text(5, 1, "<b>y</b>")
    for req in seen:
        assert "parse_mode" not in json.loads(req.content)


async def test_403_is_blocked():
    tg, _ = client_with(lambda r: httpx.Response(403, json={"ok": False, "error_code": 403,
                                                            "description": "Forbidden: bot was blocked by the user"}))
    res = await tg.send_message(5, "x")
    assert not res.ok and res.blocked and res.retry_after is None


async def test_429_gives_retry_after():
    tg, _ = client_with(lambda r: httpx.Response(429, json={"ok": False, "error_code": 429,
                                                            "parameters": {"retry_after": 17}}))
    res = await tg.send_message(5, "x")
    assert not res.ok and res.retry_after == 17 and not res.blocked


async def test_timeout_is_error_not_raise():
    def boom(request):
        raise httpx.ConnectTimeout("slow")

    tg, _ = client_with(boom)
    res = await tg.send_message(5, "x")
    assert not res.ok and res.error == "network"


async def test_server_error_code_only():
    tg, _ = client_with(lambda r: httpx.Response(500, text="<html>secret page</html>"))
    res = await tg.send_message(5, "x")
    assert not res.ok and res.error == "http_500"


async def test_edit_not_modified_is_ok():
    tg, _ = client_with(lambda r: httpx.Response(400, json={
        "ok": False, "error_code": 400,
        "description": "Bad Request: message is not modified: specified new message content is the same"}))
    res = await tg.edit_message_text(5, 9, "same")
    assert res.ok


async def test_set_webhook_sends_secret_and_allowed_updates():
    tg, seen = client_with(lambda r: ok(True))
    res = await tg.set_webhook("https://api.example.uz/api/tg/webhook", "s" * 40)
    assert res.ok
    body = json.loads(seen[0].content)
    assert body["url"] == "https://api.example.uz/api/tg/webhook"
    assert body["secret_token"] == "s" * 40
    assert body["allowed_updates"] == ["message", "callback_query"]


async def test_answer_callback_query():
    tg, seen = client_with(lambda r: ok(True))
    res = await tg.answer_callback_query("cb1", "Tayyor")
    assert res.ok
    assert json.loads(seen[0].content) == {"callback_query_id": "cb1", "text": "Tayyor"}


async def test_token_never_in_repr():
    tg, _ = client_with(lambda r: ok(True))
    assert TOKEN not in repr(tg)


async def test_send_photo_multipart_and_file_id():
    result = {"message_id": 9, "photo": [{"file_id": "small", "width": 90}, {"file_id": "big", "width": 1280}]}
    tg, seen = client_with(lambda r: ok(result))
    res = await tg.send_photo(5, b"\xff\xd8jpegbytes", "🧾 JB-00001")
    assert res.ok and res.file_id == "big" and res.message_id == 9
    assert seen[0].url.path == f"/bot{TOKEN}/sendPhoto"
    assert seen[0].headers["content-type"].startswith("multipart/form-data")
    raw = seen[0].content
    assert b"\xff\xd8jpegbytes" in raw and b'name="chat_id"' in raw and "🧾 JB-00001".encode() in raw


async def test_send_photo_by_file_id_is_json():
    tg, seen = client_with(lambda r: ok({"message_id": 10, "photo": [{"file_id": "big"}]}))
    res = await tg.send_photo(6, "big", "🧾 JB-00001")
    assert res.ok and json.loads(seen[0].content)["photo"] == "big"


async def test_send_with_reply_markup():
    tg, seen = client_with(lambda r: ok({"message_id": 2}))
    await tg.send_message(5, "Nomer", reply_markup={"remove_keyboard": True})
    assert json.loads(seen[0].content)["reply_markup"] == {"remove_keyboard": True}
