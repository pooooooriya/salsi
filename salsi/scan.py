"""The scanner: find loan words in Persian prose and propose equivalents.

Design rules, in priority order:

1. **Never guess silently.** Every finding carries the span it came from, the
   lexicon entry it matched, and how it was matched (bare, inflected, phrase).
2. **Longest match wins.** ``آنتی اسید`` is one entry, not ``آنتی`` plus a
   miss; multi-word entries are tried before their first word.
3. **Suggest, do not decide.** The scanner produces candidates. Only the
   ``curated`` level is considered settled enough to apply mechanically -- see
   :mod:`salsi.guards` for why.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .guards import Guards, protected_regions
from .lexicon import CuratedRule, Entry, Lexicon, Sense
from .morphology import Analysis, analyses, light_verb_infinitive
from .normalize import ZWNJ, collapse, normalize

#: The hamze written above a final ه to mark ezafe: ``خانهٔ من``.
EZAFE = "\u0654"

#: A Persian "word" for tokenising: letters, diacritics and the half-space.
TOKEN_RE = re.compile(rf"[ؠ-ٟٮ-ۿ{ZWNJ}]+")

LEVELS = ("safe", "standard", "pure")

#: How many whitespace-separated words a single finding may span.
MAX_PHRASE_TOKENS = 4


@dataclass(frozen=True)
class Suggestion:
    """One replacement candidate, ready to drop into the text."""

    text: str              # with the original word's affixes reattached
    base: str              # the lexicon's citation form
    sense: Sense
    curated: bool = False

    @property
    def label(self) -> str:
        return self.sense.label()


def conjugate_like(term: str, original_verb: str) -> str:
    """Carry a compound verb's inflection over to its replacement.

    The lexicon lists ``دانلود کردن`` and offers ``بارگیری کردن``, but the text
    said ``دانلود کنید``. Dropping the citation form in would produce
    ``بارگیری کردن`` mid-sentence. When the replacement ends in the same light
    verb the text inflected, that infinitive is swapped for the inflected form
    the writer actually used.

    The two light verbs have to agree. ``قرار گرفتن`` is replaced by
    ``نهاده شدن``, and pasting the original ``بگیرد`` onto it would produce
    ``نهاده بگیرد``. Where the verbs differ -- or where the replacement folds
    the verb into a single word such as ``بارگرفتن`` -- the citation form is
    returned untouched for a human or model to inflect.
    """
    head, _, tail = term.rpartition(" ")
    if not head:
        return term
    if light_verb_infinitive(tail) != light_verb_infinitive(original_verb):
        return term
    return f"{head} {original_verb}"


@dataclass
class Finding:
    start: int
    end: int
    surface: str
    entry: Entry
    analysis: Analysis
    suggestions: list[Suggestion]
    level: str
    line: int = 0
    column: int = 0
    context: str = ""

    @property
    def inflected(self) -> bool:
        return not self.analysis.is_bare

    @property
    def ambiguous(self) -> bool:
        """More than one sense: a human or model must pick.

        A curated word is never ambiguous -- being on that list is precisely
        the statement that its sense here is settled.
        """
        return self.level != "curated" and self.entry.is_multi_sense()

    @property
    def best(self) -> Suggestion | None:
        return self.suggestions[0] if self.suggestions else None

    def to_dict(self) -> dict:
        return {
            "line": self.line,
            "column": self.column,
            "start": self.start,
            "end": self.end,
            "surface": self.surface,
            "lemma": self.entry.word,
            "level": self.level,
            "inflected": self.inflected,
            "ambiguous": self.ambiguous,
            "context": self.context,
            "suggestions": [
                {
                    "text": s.text,
                    "base": s.base,
                    "sense": s.label,
                    "curated": s.curated,
                }
                for s in self.suggestions
            ],
        }


@dataclass
class ScanOptions:
    level: str = "standard"
    topic: str | None = None
    markdown: bool = True
    max_suggestions: int = 4
    context_chars: int = 40

    def __post_init__(self) -> None:
        if self.level not in LEVELS:
            raise ValueError(f"level must be one of {LEVELS}, got {self.level!r}")


class Scanner:
    def __init__(
        self,
        lexicon: Lexicon,
        guards: Guards,
        curated: dict[str, CuratedRule] | None = None,
        options: ScanOptions | None = None,
    ) -> None:
        self.curated = curated or {}
        # Curated rules can name words the lexicon has no entry for, so the
        # lexicon is widened to include them before any matching happens.
        self.lexicon = lexicon.with_curated(self.curated)
        self.guards = guards
        self.options = options or ScanOptions()

    # -- matching ----------------------------------------------------------

    def _phrase_entry(self, tokens: list[str]) -> tuple[Entry, Analysis, str | None] | None:
        """Match a run of words against a multi-word entry.

        Compound verbs are the reason this is not a plain lookup: the lexicon
        holds ``کنترل کردن`` while the text says ``کنترل می‌کنند``, so the final
        word is put back into its infinitive before looking up -- and the form
        the writer used is carried out for the replacement to reuse.
        """
        span = " ".join(tokens)
        for entry in self.lexicon.lookup(span, tokens=len(tokens)):
            return entry, Analysis(span), None

        infinitive = light_verb_infinitive(tokens[-1])
        if infinitive and infinitive != tokens[-1]:
            rebuilt = " ".join([*tokens[:-1], infinitive])
            for entry in self.lexicon.lookup(rebuilt, tokens=len(tokens)):
                return entry, Analysis(rebuilt), tokens[-1]
        return None

    def _word_entry(self, token: str) -> tuple[Entry, Analysis, str | None] | None:
        """Match a single word, falling back to morphological analysis."""
        for analysis in analyses(token):
            for entry in self.lexicon.lookup(analysis.stem, tokens=1):
                return entry, analysis, None
        return None

    # -- filtering ---------------------------------------------------------

    def _curated_terms(self, word: str) -> tuple[str, ...] | None:
        """Settled replacements for a word, following it into compound verbs.

        ``دانلود`` is curated, so ``دانلود کردن`` must be settled too. Listing
        every compound verb separately would be a maintenance trap, so the noun
        is looked up and the light verb reattached: ``بارگیری کردن``, which
        :func:`conjugate_like` then inflects to match the sentence.
        """
        rule = self.curated.get(collapse(word))
        if rule is not None:
            return rule.terms
        head, _, tail = word.rpartition(" ")
        infinitive = light_verb_infinitive(tail) if head else None
        if infinitive is None:
            return None
        rule = self.curated.get(collapse(head))
        return tuple(f"{term} {infinitive}" for term in rule.terms) if rule else None

    def _allowed(self, entry: Entry) -> str | None:
        """The level this entry qualifies for, or ``None`` to skip it."""
        if self._curated_terms(entry.word) is not None:
            return "curated"
        if self.options.level == "safe":
            return None
        allow_naturalized = self.options.level == "pure"
        for candidate in _guardable_forms(entry.word):
            if self.guards.blocks(candidate, allow_naturalized=allow_naturalized):
                return None
        return "lexicon"

    def _suggestions(
        self,
        entry: Entry,
        analysis: Analysis,
        level: str,
        verb: str | None,
        surface: str = "",
    ) -> list[Suggestion]:
        """Rank replacements: curated first, then the topic's sense, then order."""
        # ``روزمرهٔ`` carries its ezafe in the spelling. Normalisation drops the
        # mark so the lookup can succeed, so it is put back on the replacement.
        ezafe = EZAFE if surface.endswith((EZAFE, "ۀ")) else ""

        def dress(term: str) -> str:
            out = analysis.reattach(conjugate_like(term, verb) if verb else term)
            return out + ezafe if ezafe and out.endswith("ه") else out

        if level == "curated":
            # The curated file exists because the lexicon's own answer is wrong
            # or unusable for these words -- offering its alternatives anyway
            # would put the very suggestion we overrode back in front of the
            # writer (سرور -> شادمانی). So a curated word gets only its
            # curated replacements.
            # A bare sense, not the lexicon's: its label describes the meaning
            # the curated entry replaced, so showing it would mislead.
            sense = Sense(terms=())
            return [
                Suggestion(dress(term), term, sense, curated=True)
                for term in self._curated_terms(entry.word) or ()
            ][: self.options.max_suggestions]

        senses = list(entry.senses)
        topic = self.options.topic
        if topic:
            key = collapse(topic)
            senses.sort(key=lambda s: 0 if key and key in collapse(s.label()) else 1)

        out: list[Suggestion] = []
        seen: set[str] = set()
        for sense in senses:
            for term in sense.terms:
                if term in seen:
                    continue
                seen.add(term)
                out.append(Suggestion(dress(term), term, sense))
        return out[: self.options.max_suggestions]

    # -- driver ------------------------------------------------------------

    def scan(self, text: str) -> list[Finding]:
        text = text.replace("\r\n", "\n")
        blocked = protected_regions(text, markdown=self.options.markdown)
        tokens = [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(text)]
        line_starts = _line_starts(text)

        findings: list[Finding] = []
        index = 0
        while index < len(tokens):
            match = self._match_at(tokens, index, blocked, text)
            if match is None:
                index += 1
                continue
            finding, width = match
            _locate(finding, line_starts, text, self.options.context_chars)
            findings.append(finding)
            index += width
        return findings

    def _match_at(
        self,
        tokens: list[tuple[str, int, int]],
        index: int,
        blocked: list[tuple[int, int]],
        text: str,
    ) -> tuple[Finding, int] | None:
        """Longest match starting at ``index``, or ``None``."""
        limit = min(MAX_PHRASE_TOKENS, self.lexicon.max_tokens, len(tokens) - index)
        for width in range(limit, 0, -1):
            window = tokens[index : index + width]
            start, end = window[0][1], window[-1][2]
            if _overlaps(start, end, blocked):
                # Only this width is ruled out, not the position. A four-word
                # window starting at ``فایل`` can reach across an inline code
                # span; abandoning the position there would leave ``فایل``
                # itself unexamined while the same word is replaced elsewhere.
                continue
            if width > 1 and not _only_spaces_between(text, window):
                continue

            words = [normalize(tok) for tok, _, _ in window]
            hit = self._phrase_entry(words) if width > 1 else self._word_entry(words[0])
            if hit is None:
                continue
            entry, analysis, verb = hit
            level = self._allowed(entry)
            if level is None:
                continue
            suggestions = self._suggestions(
                entry, analysis, level, verb, surface=text[start:end]
            )
            if not suggestions:
                continue
            return (
                Finding(
                    start=start,
                    end=end,
                    surface=text[start:end],
                    entry=entry,
                    analysis=analysis,
                    suggestions=suggestions,
                    level=level,
                ),
                width,
            )
        return None


# -- helpers ---------------------------------------------------------------


def _guardable_forms(word: str) -> list[str]:
    """The forms of an entry that the guard lists should be checked against.

    A compound verb has to be judged by its noun: ``دقت`` is naturalised, so
    ``دقت کردن`` must be too, even though no list will ever spell out every
    verb built on every naturalised noun.
    """
    forms = [word]
    head, _, tail = word.rpartition(" ")
    if head and light_verb_infinitive(tail) is not None:
        forms.append(head)
    return forms


def _overlaps(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    for span_start, span_end in spans:
        if span_start >= end:
            break
        if start < span_end:
            return True
    return False


def _only_spaces_between(text: str, window: list[tuple[str, int, int]]) -> bool:
    """Phrase entries may span a space, never a line break or punctuation."""
    for (_, _, end), (_, next_start, _) in zip(window, window[1:]):
        if text[end:next_start] not in (" ", " "):
            return False
    return True


def _line_starts(text: str) -> list[int]:
    starts = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            starts.append(i + 1)
    return starts


def _locate(finding: Finding, line_starts: list[int], text: str, width: int) -> None:
    import bisect

    line = bisect.bisect_right(line_starts, finding.start) - 1
    finding.line = line + 1
    finding.column = finding.start - line_starts[line] + 1
    left = max(0, finding.start - width)
    right = min(len(text), finding.end + width)
    finding.context = text[left:right].replace("\n", " ").strip()


def apply_findings(text: str, chosen: list[tuple[Finding, str]]) -> str:
    """Rewrite ``text``, replacing each finding's span with the given string."""
    out = text
    for finding, replacement in sorted(chosen, key=lambda pair: -pair[0].start):
        out = out[: finding.start] + replacement + out[finding.end :]
    return out


__all__ = [
    "Finding",
    "MAX_PHRASE_TOKENS",
    "ScanOptions",
    "Scanner",
    "Suggestion",
    "apply_findings",
]
