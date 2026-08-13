"""Persian text normalisation.

Everything here exists to answer one question reliably: *are these two pieces
of Persian text the same word?* Persian writing offers many ways to spell the
same thing -- Arabic ك vs Persian ک, optional diacritics, half-space (ZWNJ) vs
space vs nothing -- and a lexicon lookup that ignores this finds almost nothing.

Two levels are used:

``normalize``
    Safe, meaning-preserving repairs: unify Arabic letter variants, drop
    diacritics, unify digits, collapse the several invisible space characters
    down to a real ZWNJ. Suitable for display as well as matching.

``collapse``
    Matching only. On top of ``normalize`` it removes ZWNJ and spaces entirely,
    so ``آنتی اسید``, ``آنتی‌اسید`` and ``آنتیاسید`` all become one key. Never
    show a collapsed string to a reader.
"""

from __future__ import annotations

import re
import unicodedata

ZWNJ = "‌"
ZWJ = "‍"

#: Arabic letters that Persian writes differently. Text copied from Arabic
#: keyboards, older documents or careless input mixes them freely.
LETTER_MAP = {
    "ك": "ک",
    "ي": "ی",
    "ى": "ی",
    "ﻯ": "ی",
    "ﻱ": "ی",
    "ة": "ه",
    "أ": "ا",
    "إ": "ا",
    "ٱ": "ا",
    "ﺍ": "ا",
    "ؤ": "و",
    "ۀ": "ه",
    "ﻩ": "ه",
    "ﻙ": "ک",
    "ڪ": "ک",
    "ﮐ": "ک",
    "ﯼ": "ی",
}

#: Combining marks: fathe, kasre, zamme, tanvins, shadde, sokun, superscript
#: alef, hamze above/below. The Pasban lexicon writes them liberally
#: (``پِیوَند``), but writers want the bare spelling (``پیوند``).
DIACRITICS = "".join(
    [
        "ً",  # ً
        "ٌ",  # ٌ
        "ٍ",  # ٍ
        "َ",  # َ
        "ُ",  # ُ
        "ِ",  # ِ
        "ّ",  # ّ
        "ْ",  # ْ
        "ٓ",  # ٓ
        "ٔ",  # ٔ
        "ٕ",  # ٕ
        "ٰ",  # ٰ
    ]
)
_DIACRITIC_RE = re.compile(f"[{DIACRITICS}]")

#: Invisible characters that behave like a half-space or like nothing at all.
_INVISIBLE_MAP = {
    "​": "",  # zero width space
    "‎": "",  # LRM
    "‏": "",  # RLM
    "﻿": "",  # BOM
    "­": "",  # soft hyphen
    "⁠": "",  # word joiner
    ZWJ: "",
    " ": " ",  # no-break space
    " ": " ",  # narrow no-break space
    " ": " ",  # thin space
}

_DIGIT_MAP = {
    **{chr(0x0660 + i): str(i) for i in range(10)},  # Arabic-Indic
    **{chr(0x06F0 + i): str(i) for i in range(10)},  # Persian
}

_PERSIAN_DIGITS = {str(i): chr(0x06F0 + i) for i in range(10)}

#: Consonants that exist in Arabic but not in native Persian phonology. Useful
#: as a weak hint about a word's origin -- never as proof.
ARABIC_ONLY_LETTERS = set("ثحصضطظعغق")

#: Letters Arabic does not have. A word containing one is not an Arabic loan.
PERSIAN_ONLY_LETTERS = set("پچژگ")

_PERSIAN_LETTER_RE = re.compile(r"[ؠ-يٮ-ۓۺ-ۿ]")


def strip_diacritics(text: str) -> str:
    return _DIACRITIC_RE.sub("", text)


def normalize(text: str, *, keep_diacritics: bool = False) -> str:
    """Repair spelling variants without changing what the text says."""
    text = unicodedata.normalize("NFC", text)
    out = []
    for ch in text:
        if ch in _INVISIBLE_MAP:
            out.append(_INVISIBLE_MAP[ch])
        elif ch in LETTER_MAP:
            out.append(LETTER_MAP[ch])
        elif ch in _DIGIT_MAP:
            out.append(_DIGIT_MAP[ch])
        else:
            out.append(ch)
    text = "".join(out)
    if not keep_diacritics:
        text = strip_diacritics(text)
    # Several spaces around a ZWNJ mean someone typed both; the ZWNJ wins.
    text = re.sub(f" *{ZWNJ} *", ZWNJ, text)
    return re.sub(r"[ \t]+", " ", text).strip()


def collapse(text: str) -> str:
    """Matching key: normalised, then stripped of every kind of word break."""
    return normalize(text).replace(ZWNJ, "").replace(" ", "").replace("‌", "")


def to_persian_digits(text: str) -> str:
    return "".join(_PERSIAN_DIGITS.get(ch, ch) for ch in text)


def is_persian_word(token: str) -> bool:
    """True when the token is written in Perso-Arabic script."""
    return bool(_PERSIAN_LETTER_RE.search(token))


def has_arabic_only_letters(word: str) -> bool:
    return bool(set(strip_diacritics(word)) & ARABIC_ONLY_LETTERS)


def has_persian_only_letters(word: str) -> bool:
    return bool(set(strip_diacritics(word)) & PERSIAN_ONLY_LETTERS)
