"""The Pasban lexicon: parsing, indexing and lookup.

Pasban stores each equivalent as one free-text string, but that string carries
real structure which is worth keeping -- it is what lets a rewrite pick the
*right* equivalent instead of the first one::

    آرتیکل  ->  نِوِشتار (article)؛ فِتاد (item)؛ بَند (قانون)؛ شناس‌واژه (زبان‌‌شناسی)

Read as: four distinct senses, separated by ``؛``. Each names its sense either
with the English source word or with a Persian subject label. Within a sense,
``،`` separates interchangeable synonyms::

    آئروبیک  ->  هوازیستی، هوازی

So a scanner that knows the text is about linguistics can offer ``شناس‌واژه``
for ``آرتیکل`` and stay quiet elsewhere. That structure is parsed once at build
time and shipped ready to load.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .normalize import collapse, normalize, strip_diacritics

DATA_DIR = Path(__file__).parent / "data"
LEXICON_PATH = DATA_DIR / "lexicon.json"

#: Pasban annotates in three brackets. Parentheses carry the sense label -- the
#: English source word or a subject area. Square brackets and guillemets carry
#: an editorial aside about the head word itself ("سَروَر به چم بزرگ و پیشوا
#: پارسی است"), which is commentary, never a replacement.
_PAREN_RE = re.compile(r"\(([^)]*)\)")
_BRACKET_RE = re.compile(r"\[([^\]]*)\]|«([^»]*)»")
_LATIN_RE = re.compile(r"[A-Za-z]")
_SENSE_SEP = "؛"
_TERM_SEP = re.compile(r"[،,]")

#: Placeholder text Pasban uses where an equivalent is still undecided.
_PLACEHOLDERS = {"در گزینش"}

#: Some entries carry a remark about the head word without bracketing it --
#: "تَرَکّه (ترکیدنی) پارسی است". Read as a term it would tell a writer to
#: replace ترکه with the sentence "ترکه پارسی است".
_COMMENTARY_RE = re.compile(
    r"(پارسی(‌| )?(است|اند|اَند)|به این دو چم|دیسهٔ? نادرست|نویسش درست)"
)


@dataclass(frozen=True)
class Sense:
    """One meaning of a loan word, with its interchangeable equivalents."""

    terms: tuple[str, ...]
    note: str | None = None       # Persian subject or register label
    gloss: str | None = None      # English source word, when Pasban gives one
    aside: str | None = None      # editorial remark about the head word

    def label(self) -> str:
        if self.gloss and self.note:
            return f"{self.gloss} / {self.note}"
        return self.gloss or self.note or ""


@dataclass(frozen=True)
class Entry:
    word: str                     # normalised loan word, as a writer types it
    senses: tuple[Sense, ...]
    tokens: int                   # word count, for phrase matching
    key: str                      # collapsed matching key
    raw: str                      # Pasban's original definition string

    @property
    def all_terms(self) -> list[str]:
        return [t for sense in self.senses for t in sense.terms]

    def primary(self) -> str | None:
        return self.senses[0].terms[0] if self.senses and self.senses[0].terms else None

    def is_multi_sense(self) -> bool:
        return len(self.senses) > 1


def parse_definition(definition: str) -> tuple[Sense, ...]:
    """Split one Pasban definition string into structured senses."""
    senses: list[Sense] = []
    for chunk in definition.split(_SENSE_SEP):
        chunk = chunk.strip()
        if not chunk:
            continue
        notes = [m.strip().lstrip("=").strip() for m in _PAREN_RE.findall(chunk)]
        asides = [next(g for g in m if g).strip() for m in _BRACKET_RE.findall(chunk)]
        body = _BRACKET_RE.sub(" ", _PAREN_RE.sub(" ", chunk))
        terms = tuple(
            t
            for t in (normalize(strip_diacritics(part)) for part in _TERM_SEP.split(body))
            if t and t not in _PLACEHOLDERS and not _COMMENTARY_RE.search(t)
        )
        if not terms:
            continue
        gloss = next((n for n in notes if n and _LATIN_RE.search(n)), None)
        note = next((n for n in notes if n and not _LATIN_RE.search(n)), None)
        senses.append(
            Sense(
                terms=terms,
                note=note or None,
                gloss=gloss or None,
                aside=asides[0] if asides else None,
            )
        )
    return tuple(senses)


def build_entry(word: str, definition: str) -> Entry | None:
    senses = parse_definition(definition)
    clean_word = normalize(word)
    if not senses or not clean_word:
        return None
    return Entry(
        word=clean_word,
        senses=senses,
        tokens=len(clean_word.split()),
        key=collapse(clean_word),
        raw=definition,
    )


class Lexicon:
    """Loaded dictionary with a collapsed-key index.

    Lookup is by collapsed key so spelling variance in the input does not
    matter. Multi-word entries additionally have to agree on word count, which
    stops a two-word span from matching a one-word entry that merely looks the
    same once spaces are removed.
    """

    def __init__(self, entries: list[Entry], meta: dict | None = None) -> None:
        self.entries = entries
        self.meta = meta or {}
        self.by_key: dict[str, list[Entry]] = {}
        for entry in entries:
            self.by_key.setdefault(entry.key, []).append(entry)
        self.max_tokens = max((e.tokens for e in entries), default=1)

    # -- construction ------------------------------------------------------

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Lexicon":
        target = Path(path) if path else LEXICON_PATH
        if not target.exists():
            raise FileNotFoundError(
                f"lexicon not found at {target}. Build it from Pasban's release with:\n"
                f"    python3 scripts/fetch_lexicon.py"
            )
        payload = json.loads(target.read_text(encoding="utf-8"))
        entries = [
            Entry(
                word=row["w"],
                senses=tuple(
                    Sense(
                        terms=tuple(s["t"]),
                        note=s.get("n"),
                        gloss=s.get("g"),
                        aside=s.get("a"),
                    )
                    for s in row["s"]
                ),
                tokens=row["c"],
                key=row["k"],
                raw=row.get("r", ""),
            )
            for row in payload["entries"]
        ]
        return cls(entries, payload.get("meta", {}))

    @classmethod
    def from_pairs(cls, pairs: list[tuple[str, str]], meta: dict | None = None) -> "Lexicon":
        entries = [e for e in (build_entry(w, d) for w, d in pairs) if e is not None]
        return cls(entries, meta)

    def to_payload(self) -> dict:
        return {
            "meta": self.meta,
            "entries": [
                {
                    "w": e.word,
                    "k": e.key,
                    "c": e.tokens,
                    "r": e.raw,
                    "s": [
                        {
                            k: v
                            for k, v in (
                                ("t", list(s.terms)),
                                ("n", s.note),
                                ("g", s.gloss),
                                ("a", s.aside),
                            )
                            if v
                        }
                        for s in e.senses
                    ],
                }
                for e in self.entries
            ],
        }

    # -- lookup ------------------------------------------------------------

    def lookup(self, text: str, *, tokens: int | None = None) -> list[Entry]:
        """Find entries for a surface string.

        ``tokens`` is the number of whitespace-separated words the span covers.
        A span of more than one word must match an entry of the same width; a
        single word may match anything, since ZWNJ compounds collapse to the
        same key as their spaced spelling.
        """
        found = self.by_key.get(collapse(text), [])
        if tokens is not None and tokens > 1:
            found = [e for e in found if e.tokens == tokens]
        return found

    def with_curated(self, curated: dict[str, "CuratedRule"]) -> "Lexicon":
        """Return a lexicon that also knows the curated-only words.

        The curated file is not merely an override layer. Pasban has no entry
        for some loan words, and leaves others as ``در گزینش`` -- undecided --
        which the parser drops. Without this, a curated rule for such a word
        could never fire, because matching starts from a lexicon entry.
        """
        extra = [rule.as_entry() for key, rule in curated.items() if key not in self.by_key]
        if not extra:
            return self
        return Lexicon(self.entries + extra, self.meta)

    def __contains__(self, text: str) -> bool:
        return collapse(text) in self.by_key

    def __len__(self) -> int:
        return len(self.entries)


def load_word_list(path: Path) -> set[str]:
    """Read a ``#``-commented, one-entry-per-line list into collapsed keys."""
    if not path.exists():
        return set()
    keys = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            keys.add(collapse(line))
    return keys


@dataclass(frozen=True)
class CuratedRule:
    """A settled replacement, kept outside the lexicon on purpose."""

    word: str
    terms: tuple[str, ...]

    def as_entry(self) -> Entry:
        return Entry(
            word=self.word,
            senses=(Sense(terms=self.terms),),
            tokens=len(self.word.split()),
            key=collapse(self.word),
            raw="",
        )


def load_curated(path: Path) -> dict[str, CuratedRule]:
    """Read the curated overrides: ``loanword <TAB> equivalent[, equivalent]``.

    These are the replacements considered settled enough to apply without a
    human in the loop, so the file is deliberately hand-maintained rather than
    derived. See CONTRIBUTING.md for what earns a place here.
    """
    if not path.exists():
        return {}
    out: dict[str, CuratedRule] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or "\t" not in line:
            continue
        word, equivalents = line.split("\t", 1)
        word = normalize(word)
        terms = tuple(normalize(t) for t in _TERM_SEP.split(equivalents) if t.strip())
        if word and terms:
            out[collapse(word)] = CuratedRule(word=word, terms=terms)
    return out


__all__ = [
    "Entry",
    "Lexicon",
    "Sense",
    "build_entry",
    "load_curated",
    "load_word_list",
    "parse_definition",
]
