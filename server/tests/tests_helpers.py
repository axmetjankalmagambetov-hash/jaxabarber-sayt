DEAD_ASYNC_URL = "postgresql+asyncpg://nobody:nothing@127.0.0.1:1/none"


class FakeTelegram:
    """Stands in for TelegramClient in tests: records calls, answers from per-chat scripts."""

    def __init__(self, script=None):
        from jaxa_api.services.telegram import TgResult

        self.TgResult = TgResult
        self.script = script or {}  # chat_id -> TgResult (or a list consumed one per call)
        self.sent: list[tuple[int, str, object]] = []
        self.edited: list[tuple[int, int, str, object]] = []
        self.answered: list[tuple[str, object]] = []
        self.webhooks: list[tuple[str, str]] = []
        self.photos: list[tuple[int, object, str]] = []
        self.photo_script: dict = {}  # chat_id -> TgResult (or a list consumed one per call)
        self.next_id = 1000

    def _result(self, chat_id):
        res = self.script.get(chat_id)
        if isinstance(res, list):
            res = res.pop(0) if res else None
        if res is None:
            self.next_id += 1
            return self.TgResult(ok=True, message_id=self.next_id)
        return res

    async def send_message(self, chat_id, text, keyboard=None, reply_markup=None):
        self.sent.append((chat_id, text, reply_markup if reply_markup is not None else keyboard))
        return self._result(chat_id)

    async def edit_message_text(self, chat_id, message_id, text, keyboard=None):
        self.edited.append((chat_id, message_id, text, keyboard))
        return self.TgResult(ok=True)

    async def answer_callback_query(self, callback_id, text=None):
        self.answered.append((callback_id, text))
        return self.TgResult(ok=True)

    async def send_photo(self, chat_id, photo, caption):
        self.photos.append((chat_id, photo, caption))
        res = self.photo_script.get(chat_id)
        if isinstance(res, list):
            res = res.pop(0) if res else None
        if res is None:
            self.next_id += 1
            return self.TgResult(ok=True, message_id=self.next_id, file_id="FILE-1")
        return res

    async def set_webhook(self, url, secret):
        self.webhooks.append((url, secret))
        return self.TgResult(ok=True)


def use_env(monkeypatch, **env):
    """Set env vars for one test and reload the cached settings; call the returned function at teardown."""
    from jaxa_api.config import get_settings
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()

    def done():
        monkeypatch.undo()
        get_settings.cache_clear()
    return done
