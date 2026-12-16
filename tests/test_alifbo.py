"""Letters of the site languages: Karakalpak 2016 Latin, Uzbek current orthography -> the 2026 alphabet."""
import alifbo


def test_typed_apostrophes_become_the_right_uzbek_characters():
    assert alifbo.normalize_uz("so'm, Qo`ng'iroq, ta'lim, o‘zi") == "soʻm, Qoʻngʻiroq, taʼlim, oʻzi"


def test_uzbek_2026_letters():
    assert alifbo.uz("Qoʻngʻiroq", "2026") == "Qönğiroq"
    assert alifbo.uz("Chorshanba, Shanba, SHANBA, ochiq", "2026") == "Çorşanba, Şanba, ŞANBA, oçiq"
    assert alifbo.uz("Oʻzbekcha", "2026") == "Özbekça"
    assert alifbo.uz("taʼlim", "2026") == "taʼlim"  # the tutuq belgisi stays


def test_uzbek_current_letters_on_request():
    assert alifbo.uz("Qo'ng'iroq", "1995") == "Qoʻngʻiroq"


def test_brand_names_and_links_are_never_respelled():
    text = "Telegramda ochiladi: https://t.me/salon_jaziliw_bot, @jaxabarbersatiw_bot, Instagramda"
    assert alifbo.uz(text, "2026") == "Telegramda oçiladi: https://t.me/salon_jaziliw_bot, @jaxabarbersatiw_bot, Instagramda"


def test_karakalpak_capital_of_dotless_i():
    assert alifbo.caps("Usta haqqında", "qq") == "USTA HAQQÍNDA"
    assert alifbo.caps("búgin", "qq") == "BÚGIN"
    assert alifbo.caps("aldınǵa, kóriń", "qq") == "ALDÍNǴA, KÓRIŃ"
