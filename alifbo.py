"""Letters of the three site languages (owner, 2026-11-13: "use the right Karakalpak letters and the newest Uzbek ones").

Karakalpak: the Latin alphabet of the 2016 revision -
    A Á B D E F G Ǵ H X Í I J K Q L M N Ń O Ó P R S T U Ú V W Y Z Sh C Ch
    a á b d e f g ǵ h x ı i j k q l m n ń o ó p r s t u ú v w y z sh c ch
  The capital of dotless ı is Í (not I), so CSS `text-transform: uppercase` is wrong for it: `caps()` does it here.

Uzbek: texts are KEPT in the current official orthography with the right characters - oʻ gʻ with U+02BB (ʻ) and the
  tutuq belgisi U+02BC (ʼ) - and converted at build time to the alphabet of the 2026 law (signed 2026-10-21, in force
  from 2027-04-22, phased; detailed spelling rules not published yet): Sh -> Ş, Ch -> Ç, Oʻ -> Ö, Gʻ -> Ğ, the tutuq
  stays, "ng" is written the same. UZ_ALIFBO = "1995" (or the env var UZ_ALIFBO) switches back to the current letters.
"""
import os
import re

UZ_ALIFBO = os.environ.get("UZ_ALIFBO", "2026")   # the owner's choice: the newest letters

OKINA, TUTUQ = "ʻ", "ʼ"                  # ʻ in oʻ / gʻ, and the tutuq belgisi ʼ
APOSTROPHES = "'`‘’ʻʼ´"   # what people type instead of them
PROTECTED = re.compile(r"(https?://\S+|t\.me/\S+|@\w+|\b(?:Telegram|Instagram|Yandex|Navbat|Google|WhatsApp)\w*)", re.I)
TO_2026 = (("O" + OKINA, "Ö"), ("o" + OKINA, "ö"), ("G" + OKINA, "Ğ"), ("g" + OKINA, "ğ"),
           ("SH", "Ş"), ("Sh", "Ş"), ("sh", "ş"), ("CH", "Ç"), ("Ch", "Ç"), ("ch", "ç"))


def normalize_uz(text: str) -> str:
    """Typed apostrophes -> the right Uzbek characters: after o / g it is ʻ (oʻ, gʻ), elsewhere between letters ʼ."""
    if not text:
        return text
    text = re.sub(f"([oOgG])[{APOSTROPHES}]", lambda m: m.group(1) + OKINA, text)
    return re.sub(f"(?<=\\w)[{re.escape(APOSTROPHES.replace(OKINA, ''))}](?=\\w)", TUTUQ, text)


def uz(text: str, alphabet: str | None = None) -> str:
    """An Uzbek string as the site shows it: normalized, then in the chosen alphabet (brand names and links untouched)."""
    if not text:
        return text
    text = normalize_uz(text)
    if (alphabet or UZ_ALIFBO) != "2026":
        return text
    parts = PROTECTED.split(text)
    for i in range(0, len(parts), 2):  # even parts are plain text, odd parts are protected tokens
        for old, new in TO_2026:
            parts[i] = parts[i].replace(old, new)
    return "".join(parts)


def caps(text: str, lang: str) -> str:
    """Upper case that is right for every site language (Karakalpak ı -> Í)."""
    if not text:
        return text
    if lang == "qq":
        text = text.replace("ı", "Í")
    return text.upper()


def typo(text: str) -> str:
    """No line break before a dash."""
    return text.replace(" — ", " — ") if text else text
