"""A master who is connected in the Navbat bot books through his own link: t.me/<bot>?start=s_<slug>_w (bot docs §24)."""
from jaxa_api.booking_links import master_link, parse_master_link


def test_master_link_format():
    assert master_link("salon_nawbet_bot", "master-azamat") == "https://t.me/salon_nawbet_bot?start=s_master-azamat_w"


def test_master_link_needs_both_parts():
    assert master_link(None, "master-azamat") is None
    assert master_link("salon_nawbet_bot", None) is None
    assert master_link("", "") is None


def test_master_link_rejects_bad_values():
    assert master_link("salon_nawbet_bot", "Master Azamat") is None  # slug: a-z 0-9 -
    assert master_link("salon_nawbet_bot", "x&start=evil") is None
    assert master_link("bad bot", "master-azamat") is None
    assert master_link("@salon_nawbet_bot", "master-azamat") is None


def test_parse_master_link_round_trip():
    assert parse_master_link("https://t.me/salon_nawbet_bot?start=s_master-azamat_w") == ("salon_nawbet_bot", "master-azamat")


def test_parse_master_link_other_links_are_none():
    assert parse_master_link("https://t.me/jaxa_barber") is None  # the salon's general link
    assert parse_master_link("https://t.me/salon_nawbet_bot?start=s_master-azamat") is None  # QR form, not from the site
    assert parse_master_link("https://evil.com/salon_nawbet_bot?start=s_master-azamat_w") is None
    assert parse_master_link(None) is None
