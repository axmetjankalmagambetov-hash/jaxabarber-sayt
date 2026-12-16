import pytest

from jaxa_api.security import media_host, safe_url

MEDIA = "media.jaxabarber.uz"
HOSTS = {"t.me", MEDIA}


@pytest.mark.parametrize("url", [
    "javascript:alert(1)", "JaVaScRiPt:x", "data:text/html,x", "http://x.uz/a", "//evil.com/a", " javascript:x",
    "https://evil.com/a.webp", "java\tscript:x", "/\\evil.com", "https://t.me.evil.com/x", "https://user@t.me/x",
    "https://t.me:8443/x", "vbscript:x", "#x onmouseover=1", "", None, 42,
])
def test_rejects(url):
    assert safe_url(url, HOSTS) is None


@pytest.mark.parametrize("url", [
    "./assets/a.webp", "/media/a.webp", "https://t.me/salon_nawbet_bot", f"https://{MEDIA}/x.webp", "#masters",
    "HTTPS://T.ME/salon_nawbet_bot",
])
def test_allows(url):
    assert safe_url(url, HOSTS) == url


def test_media_host():
    assert media_host(f"https://{MEDIA}/bucket") == MEDIA
    assert media_host("http://x.uz") is None and media_host("") is None
