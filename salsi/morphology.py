"""Just enough Persian morphology to find a word that is not in citation form.

The lexicon stores ``فایل``, but a text says ``فایل‌ها``, ``فایلی``,
``فایل‌هایمان``. And it stores the compound verb ``کنترل کردن``, while a text
says ``کنترل می‌کنند``. Without this module a scanner finds a small fraction of
what is actually there.

The approach is deliberately generate-and-test rather than clever: propose the
stems a surface form *could* reduce to, and let the caller keep only those that
are really in the lexicon. Persian suffixes are ambiguous with ordinary letters
-- ``سیستم`` ends in the possessive ``م`` -- so a stripper that trusts itself
would produce nonsense. Requiring the stem to be a real entry makes a wrong
guess simply fail to match.
"""

from __future__ import annotations

from dataclasses import dataclass

from .normalize import ZWNJ, normalize

#: Ordered longest-first so that ``هایشان`` is tried before ``ها``.
NOMINAL_SUFFIXES = [
    "هایشان", "هایتان", "هایمان", "هایش", "هایت", "هایم", "هایی", "های", "ها",
    "ترین", "تر",
    "شان", "تان", "مان",
    "گان", "یان", "ان",
    "اش", "ات", "ام",
    "یی", "ای", "ی",
    "ش", "ت", "م",
]

#: Prefixes that attach to nouns and adjectives.
NOMINAL_PREFIXES = ["نا", "بی", "هم", "پر", "کم"]

#: The light verbs that form Persian compound verbs. ``(infinitive, present
#: stem, past stem)``.
LIGHT_VERBS = [
    ("کردن", "کن", "کرد"),
    ("شدن", "شو", "شد"),
    ("دادن", "ده", "داد"),
    ("گرفتن", "گیر", "گرفت"),
    ("زدن", "زن", "زد"),
    ("کشیدن", "کش", "کشید"),
    ("داشتن", "دار", "داشت"),
    ("بودن", "باش", "بود"),
    ("آمدن", "آی", "آمد"),
    ("یافتن", "یاب", "یافت"),
    ("ساختن", "ساز", "ساخت"),
    ("نمودن", "نما", "نمود"),
    ("خوردن", "خور", "خورد"),
    ("بردن", "بر", "برد"),
    ("آوردن", "آور", "آورد"),
]

_PERSON_ENDINGS = ["", "م", "ی", "د", "یم", "ید", "ند"]


def _conjugations(present: str, past: str) -> set[str]:
    """Every inflected form of a light verb a normal sentence might use."""
    forms: set[str] = set()
    for ending in _PERSON_ENDINGS:
        forms.add(present + ending)            # کنم        (subjunctive-ish)
        forms.add("می" + ZWNJ + present + ending)  # می‌کنم  (present)
        forms.add("ب" + present + ending)      # بکنم       (subjunctive)
        forms.add(past + ending)               # کردم       (past)
        forms.add("می" + ZWNJ + past + ending)     # می‌کردم (imperfect)
    forms.add(past + "ه")                      # کرده       (participle)
    for base in list(forms):
        forms.add("ن" + base)                  # نکردم      (negated)
        forms.add("نمی" + ZWNJ + base.removeprefix("می" + ZWNJ))
    return forms


#: surface form -> infinitive
LIGHT_VERB_FORMS: dict[str, str] = {}
for _inf, _pres, _past in LIGHT_VERBS:
    LIGHT_VERB_FORMS[_inf] = _inf
    for _form in _conjugations(_pres, _past):
        LIGHT_VERB_FORMS.setdefault(_form, _inf)


@dataclass(frozen=True)
class Analysis:
    """A candidate reading of a surface form."""

    stem: str
    prefix: str = ""
    suffix: str = ""

    @property
    def is_bare(self) -> bool:
        return not self.prefix and not self.suffix

    def reattach(self, replacement: str) -> str:
        """Put the affixes back on a replacement word.

        The suffix is *rebuilt* for the new stem rather than copied from the
        old one, because Persian suffixes change shape with what precedes them.
        ``خانه`` + indefinite is ``خانه‌ای``, but the same suffix on ``کتاب`` is
        ``کتابی``. Copying the letters across would give ``سرایای``.
        """
        out = realize_suffix(replacement, self.suffix) if self.suffix else replacement
        if self.prefix:
            out = self.prefix + ZWNJ + out
        return out


#: The possessive endings, by person, in their consonant-stem and vowel-stem
#: shapes: ``کتابم`` but ``خانه‌ام``.
_POSSESSIVE = {
    "م": ("م", "ام"), "ام": ("م", "ام"),
    "ت": ("ت", "ات"), "ات": ("ت", "ات"),
    "ش": ("ش", "اش"), "اش": ("ش", "اش"),
    "مان": ("مان", "مان"),
    "تان": ("تان", "تان"),
    "شان": ("شان", "شان"),
}

_INDEFINITE = {"ی", "ای", "یی"}
_ANIMATE_PLURAL = {"ان", "گان", "یان"}


def _ending(stem: str) -> str:
    """Which phonological class the stem ends in: ``h``, ``vowel`` or ``cons``."""
    if stem.endswith("ه"):
        return "h"           # silent he: خانه
    if stem.endswith(("ا", "و")):
        return "vowel"       # long vowel: دانا، مو
    if stem.endswith("ی"):
        return "i"           # صندلی
    return "cons"


def realize_suffix(stem: str, suffix: str) -> str:
    """Write ``suffix`` onto ``stem`` in the shape Persian actually uses.

    Only the productive suffix families are modelled. Anything unrecognised is
    appended with a half-space, which is the safer of the two wrong answers --
    it stays readable rather than fusing two words into one.
    """
    kind = _ending(stem)

    if suffix.startswith("ها") or suffix in ("تر", "ترین"):
        return stem + ZWNJ + suffix

    if suffix in _INDEFINITE:
        if kind == "h":
            return stem + ZWNJ + "ای"      # خانه‌ای
        if kind == "vowel":
            return stem + "یی"             # دانایی
        if kind == "i":
            return stem + ZWNJ + "ای"      # صندلی‌ای
        return stem + "ی"                  # کتابی

    if suffix in _ANIMATE_PLURAL:
        if kind == "h":
            return stem[:-1] + "گان"       # بنده -> بندگان
        if kind in ("vowel", "i"):
            return stem + "یان"            # دانا -> دانایان
        return stem + "ان"                 # مرد -> مردان

    if suffix in _POSSESSIVE:
        consonant_form, vowel_form = _POSSESSIVE[suffix]
        if kind == "cons":
            return stem + consonant_form
        return stem + ZWNJ + vowel_form    # خانه‌ام

    return stem + ZWNJ + suffix


def analyses(token: str, *, max_affixes: int = 2) -> list[Analysis]:
    """Candidate stems for a surface form, most specific first.

    The bare token always comes first so an exact lexicon hit wins over any
    speculative stripping.
    """
    token = normalize(token)
    seen: set[tuple[str, str, str]] = set()
    out: list[Analysis] = [Analysis(token)]
    seen.add((token, "", ""))

    def add(stem: str, prefix: str, suffix: str) -> None:
        stem = stem.strip(ZWNJ).strip()
        # Two letters is the floor for a plausible Persian stem; below that the
        # "stem" is usually the tail of an ordinary word.
        if len(stem) < 2:
            return
        marker = (stem, prefix, suffix)
        if marker not in seen:
            seen.add(marker)
            out.append(Analysis(stem, prefix, suffix))

    for suffix in NOMINAL_SUFFIXES:
        for joiner in (ZWNJ, ""):
            tail = joiner + suffix
            if token.endswith(tail) and len(token) > len(tail):
                stem = token[: -len(tail)]
                add(stem, "", suffix)
                if max_affixes > 1:
                    for prefix in NOMINAL_PREFIXES:
                        for pjoin in (ZWNJ, ""):
                            head = prefix + pjoin
                            if stem.startswith(head) and len(stem) > len(head):
                                add(stem[len(head):], prefix, suffix)

    for prefix in NOMINAL_PREFIXES:
        for joiner in (ZWNJ, ""):
            head = prefix + joiner
            if token.startswith(head) and len(token) > len(head):
                add(token[len(head):], prefix, "")

    return out


def light_verb_infinitive(token: str) -> str | None:
    """Map an inflected light verb back to its infinitive, if it is one.

    ``می‌کنند`` -> ``کردن``, so a text saying ``کنترل می‌کنند`` can be matched
    against the lexicon entry ``کنترل کردن``.
    """
    return LIGHT_VERB_FORMS.get(normalize(token))


__all__ = [
    "realize_suffix",
    "Analysis",
    "LIGHT_VERB_FORMS",
    "NOMINAL_PREFIXES",
    "NOMINAL_SUFFIXES",
    "analyses",
    "light_verb_infinitive",
]
