"""Hindi text normalisation for TTS: write numbers the way a Hindi speaker says them.

Without this the speech engine reads "₹1,250" as "एक, दो सौ पचास" and drops the rupee sign, and
"10:30 बजे" as "दस तीस बजे". Only applied to text that contains Devanagari; English text is left to
the engine's own normaliser.

    >>> normalize_hi("फीस ₹1,250 है, 10:30 बजे तक।")
    'फीस एक हज़ार दो सौ पचास रुपये है, साढ़े दस बजे तक।'
"""

import re

_UNITS = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस "
    "बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस "
    "तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस "
    "चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास "
    "पचास इक्यावन बावन तिरेपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ "
    "साठ इकसठ बासठ तिरेसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर "
    "सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी "
    "अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी "
    "नब्बे इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()
assert len(_UNITS) == 100

_SCALES = ((10**9, "अरब"), (10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ"))
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def number_hi(n: int) -> str:
    """Integer to Hindi words using the Indian system (lakh, crore). Digit-by-digit beyond 99 arab."""
    if n < 0:
        return "माइनस " + number_hi(-n)
    if n >= 100 * 10**9:
        return digits_hi(str(n))
    if n < 100:
        return _UNITS[n]
    words: list[str] = []
    for value, name in _SCALES:
        if n >= value:
            words += [number_hi(n // value), name]
            n %= value
    if n:
        words.append(_UNITS[n])
    return " ".join(words)


def digits_hi(s: str) -> str:
    return " ".join(_UNITS[int(c)] for c in s if c.isdigit())


def _decimal(int_part: str, frac: str) -> str:
    return f"{number_hi(int(int_part))} दशमलव {digits_hi(frac)}"


def _amount(raw: str) -> str:
    whole, _, frac = raw.replace(",", "").partition(".")
    words = f"{number_hi(int(whole))} रुपये"
    paise = int((frac + "00")[:2]) if frac else 0
    return f"{words} {number_hi(paise)} पैसे" if paise else words


def _hour(h: int) -> int:
    return 12 if h % 12 == 0 else h % 12


def _time(h: int, m: int) -> str:
    if m == 0:
        return number_hi(h)
    if m == 30:
        return {1: "डेढ़", 2: "ढाई"}.get(_hour(h), f"साढ़े {number_hi(_hour(h))}")
    if m == 15:
        return f"सवा {number_hi(_hour(h))}"
    if m == 45:
        return "पौने दो" if _hour(h) == 1 else f"पौने {number_hi(_hour(h) % 12 + 1)}"
    return f"{number_hi(h)} बजकर {number_hi(m)} मिनट"


_CURRENCY = re.compile(r"(?:₹|\bRs\.?|\bINR)\s?(\d[\d,]*(?:\.\d{1,2})?)(?:\s?/-)?", re.IGNORECASE)
_TIME = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b(\s*बजे)?")
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s?%")
_GROUPED = re.compile(r"\b\d{1,3}(?:,\d{2,3})+\b")
_DECIMAL = re.compile(r"\b(\d+)\.(\d+)\b")
_INTEGER = re.compile(r"\b\d+\b")


def _time_sub(m: re.Match[str]) -> str:
    h, mins, baje = int(m.group(1)), int(m.group(2)), m.group(3)
    spoken = _time(h, mins)
    if "बजकर" in spoken:
        return spoken  # "दस बजकर बीस मिनट" already says the hour; drop a trailing बजे
    return spoken + (baje or "")


def _number_word(raw: str) -> str:
    # Long unseparated digit runs are phone numbers, PINs or ids: read them digit by digit.
    if len(raw) >= 7 or (len(raw) > 1 and raw.startswith("0")):
        return digits_hi(raw)
    return number_hi(int(raw))


def normalize_hi(text: str) -> str:
    """Spell out numbers, money, percentages and clock times in Hindi. No-op without Devanagari."""
    if not DEVANAGARI.search(text):
        return text
    text = text.translate(_DEV_DIGITS)
    text = _CURRENCY.sub(lambda m: _amount(m.group(1)), text)
    text = _TIME.sub(_time_sub, text)
    text = _PERCENT.sub(
        lambda m: (_decimal(*m.group(1).split(".")) if "." in m.group(1) else number_hi(int(m.group(1)))) + " प्रतिशत",
        text,
    )
    text = _GROUPED.sub(lambda m: number_hi(int(m.group(0).replace(",", ""))), text)
    text = _DECIMAL.sub(lambda m: _decimal(m.group(1), m.group(2)), text)
    return _INTEGER.sub(lambda m: _number_word(m.group(0)), text)
