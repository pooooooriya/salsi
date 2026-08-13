"""What must not be rewritten.

This module is the reason the tool is safe to point at real documents. A word
list alone would happily "correct" a variable name, a citation, a drug name or
a URL. Two independent defences stop that:

**Protected regions** -- stretches of a document that are not prose at all:
code fences, inline code, URLs, e-mail addresses, HTML tags, LaTeX maths, YAML
front matter, markdown link targets. Nothing inside them is ever offered for
replacement, whatever it says.

**Protected vocabulary** -- words that are prose but must keep their form:
proper nouns, units, standardised technical terminology. These come from
opt-in domain files, so a medical article can protect drug names without a
software article having to carry them.

Separately, ``naturalized.txt`` lists loan words so embedded in ordinary
Persian that replacing them costs more in readability than it gains in purity.
Those are not "protected" -- a writer doing full سره‌نویسی can ask for them
with ``--level pure`` -- they are simply off by default.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .lexicon import load_word_list
from .normalize import collapse, is_persian_word

DATA_DIR = Path(__file__).parent / "data"
PROTECTED_DIR = DATA_DIR / "protected"
NATURALIZED_PATH = DATA_DIR / "naturalized.txt"

#: Regions that are never prose. Order does not matter; spans are merged.
REGION_PATTERNS: dict[str, re.Pattern[str]] = {
    "code_fence": re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", re.S | re.M),
    "indented_code": re.compile(r"^(?: {4}|\t).*$", re.M),
    "inline_code": re.compile(r"`[^`\n]+`"),
    "front_matter": re.compile(r"\A---\n.*?\n---\n", re.S),
    "url": re.compile(r"\b(?:https?://|www\.|ftp://)\S+"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    "html_tag": re.compile(r"</?[A-Za-z][^>]*>"),
    "math_block": re.compile(r"\$\$.*?\$\$", re.S),
    "math_inline": re.compile(r"(?<!\$)\$[^$\n]+\$"),
    "link_target": re.compile(r"\]\([^)]*\)"),
    "reference": re.compile(r"^\[[^\]]+\]:\s*\S+$", re.M),
    # A blockquote is someone else's words. Rewriting inside one misquotes them,
    # so it is excluded outright rather than left to judgement.
    "blockquote": re.compile(r"^[ \t]*>.*$", re.M),
    "latin_run": re.compile(r"[A-Za-z][A-Za-z0-9_.+#/-]*"),
}

#: Patterns whose meaning depends on markdown; skipped for plain text.
MARKDOWN_ONLY = {"code_fence", "indented_code", "inline_code", "front_matter",
                 "link_target", "reference", "blockquote"}


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not spans:
        return []
    spans = sorted(spans)
    merged = [spans[0]]
    for start, end in spans[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def protected_regions(text: str, *, markdown: bool = True) -> list[tuple[int, int]]:
    """Character spans of ``text`` that must be left exactly as they are."""
    spans: list[tuple[int, int]] = []
    for name, pattern in REGION_PATTERNS.items():
        if not markdown and name in MARKDOWN_ONLY:
            continue
        spans.extend(match.span() for match in pattern.finditer(text))
    return _merge(spans)


def available_domains() -> list[str]:
    if not PROTECTED_DIR.exists():
        return []
    return sorted(p.stem for p in PROTECTED_DIR.glob("*.txt"))


@dataclass
class Guards:
    """Vocabulary that is off limits, assembled from the selected domains."""

    protected: set[str] = field(default_factory=set)
    naturalized: set[str] = field(default_factory=set)
    domains: tuple[str, ...] = ()

    @classmethod
    def load(
        cls,
        domains: list[str] | None = None,
        *,
        extra_files: list[Path] | None = None,
        extra_words: list[str] | None = None,
    ) -> "Guards":
        """Assemble guards from ``general`` plus any requested domains.

        ``general`` is always included: it holds the things no document of any
        kind wants rewritten -- units, country and language names, the days of
        the week, widely used brand names.
        """
        selected = ["general", *(domains or [])]
        protected: set[str] = set()
        used: list[str] = []
        for name in dict.fromkeys(selected):
            path = PROTECTED_DIR / f"{name}.txt"
            if path.exists():
                protected |= load_word_list(path)
                used.append(name)
        for path in extra_files or []:
            protected |= load_word_list(Path(path))
        protected |= {collapse(word) for word in (extra_words or []) if word.strip()}
        return cls(
            protected=protected,
            naturalized=load_word_list(NATURALIZED_PATH),
            domains=tuple(used),
        )

    def is_protected(self, word: str) -> bool:
        return collapse(word) in self.protected

    def is_naturalized(self, word: str) -> bool:
        return collapse(word) in self.naturalized

    def blocks(self, word: str, *, allow_naturalized: bool) -> str | None:
        """Reason this word is off limits, or ``None`` if it may be offered."""
        if not is_persian_word(word):
            return "not Persian script"
        if self.is_protected(word):
            return "protected term"
        if not allow_naturalized and self.is_naturalized(word):
            return "naturalised in everyday Persian"
        return None


__all__ = [
    "Guards",
    "MARKDOWN_ONLY",
    "REGION_PATTERNS",
    "available_domains",
    "protected_regions",
]
