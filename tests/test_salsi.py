"""Tests for the scanner.

The bar these set is not "does it find words" but "does it refuse to break
things" -- the guards, the sense handling and the morphology are what decide
whether this tool is safe to point at a real document.

Run with: python3 -m unittest discover tests
"""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from salsi.guards import Guards, protected_regions  # noqa: E402
from salsi.lexicon import CuratedRule, Lexicon, parse_definition  # noqa: E402
from salsi.morphology import (  # noqa: E402
    analyses,
    light_verb_infinitive,
    realize_suffix,
)
from salsi.normalize import ZWNJ, collapse, normalize  # noqa: E402
from salsi.scan import ScanOptions, Scanner, apply_findings, conjugate_like  # noqa: E402

FIXTURE = [
    ("سیستم", "سامانه (system)"),
    ("فایل", "(=file) پَروَنده"),
    ("سرور", "شادمانی (سُرور به چم خوشحالی)؛ زاوَر (server)؛ [سَروَر پارسی است]"),
    ("دانلود کردن", "بارگیری کردن، بارگرفتن"),
    ("قرار گرفتن", "نهاده شدن"),
    ("استرس", "دِلهُره (روانی)؛ تَنِش (مکانیک)"),
    ("آنتی اسید", "پادتُرشا"),
    ("خانه", "سَرای"),
    ("کتاب", "نِبیگ"),
    ("الگوریتم", "روال‌واره"),
    ("اقتضا", "در گزینش"),
]


def make_scanner(**options) -> Scanner:
    lexicon = Lexicon.from_pairs(FIXTURE)
    guards = Guards.load(options.pop("domains", None))
    curated = options.pop("curated", {"سرور": ["کارساز"]})
    rules = {
        collapse(word): CuratedRule(word=word, terms=tuple(terms))
        for word, terms in curated.items()
    }
    return Scanner(lexicon, guards, rules, ScanOptions(**options))


class NormalizeTest(unittest.TestCase):
    def test_arabic_variants_unify(self):
        self.assertEqual(normalize("كتاب"), "کتاب")
        self.assertEqual(normalize("مي‌رود"), "می" + ZWNJ + "رود")

    def test_diacritics_are_dropped(self):
        self.assertEqual(normalize("پِیوَند"), "پیوند")

    def test_collapse_unifies_word_breaks(self):
        """The three ways to write a compound must reach the same entry."""
        forms = ["آنتی اسید", f"آنتی{ZWNJ}اسید", "آنتیاسید"]
        self.assertEqual(len({collapse(f) for f in forms}), 1)


class LexiconTest(unittest.TestCase):
    def test_senses_split_on_semicolon(self):
        senses = parse_definition("دِلهُره (روانی)؛ تَنِش (مکانیک)")
        self.assertEqual([s.terms for s in senses], [("دلهره",), ("تنش",)])
        self.assertEqual([s.note for s in senses], ["روانی", "مکانیک"])

    def test_synonyms_split_on_comma(self):
        self.assertEqual(parse_definition("هوازیستی، هوازی")[0].terms, ("هوازیستی", "هوازی"))

    def test_english_gloss_is_kept_apart_from_subject_note(self):
        sense = parse_definition("پَروَنده (=file)")[0]
        self.assertEqual(sense.gloss, "file")
        self.assertIsNone(sense.note)

    def test_square_brackets_are_commentary_not_a_replacement(self):
        """``[سَروَر پارسی است]`` is a remark about the word, not an equivalent."""
        senses = parse_definition("زاوَر (server)؛ [سَروَر پارسی است]")
        self.assertEqual(len(senses), 1)
        self.assertNotIn("سرور پارسی است", senses[0].terms)

    def test_placeholder_entries_are_dropped(self):
        """Pasban writes 'در گزینش' where no equivalent has been chosen yet."""
        lexicon = Lexicon.from_pairs(FIXTURE)
        self.assertEqual(lexicon.lookup("اقتضا"), [])


class MorphologyTest(unittest.TestCase):
    def test_suffix_is_rebuilt_for_the_new_stem(self):
        # Copying the old suffix across would give سرایای / خانهی.
        self.assertEqual(realize_suffix("سرا", "ی"), "سرایی")
        self.assertEqual(realize_suffix("خانه", "ی"), f"خانه{ZWNJ}ای")
        self.assertEqual(realize_suffix("کتاب", "ی"), "کتابی")
        self.assertEqual(realize_suffix("بنده", "ان"), "بندگان")
        self.assertEqual(realize_suffix("خانه", "م"), f"خانه{ZWNJ}ام")
        self.assertEqual(realize_suffix("کتاب", "م"), "کتابم")

    def test_ambiguous_stripping_is_harmless(self):
        """سیستم ends in the possessive م; the bare form must still win."""
        self.assertEqual(analyses("سیستم")[0].stem, "سیستم")

    def test_light_verbs_map_to_infinitives(self):
        self.assertEqual(light_verb_infinitive(f"می{ZWNJ}کنند"), "کردن")
        self.assertEqual(light_verb_infinitive("شد"), "شدن")
        self.assertIsNone(light_verb_infinitive("سیستم"))

    def test_conjugation_only_carries_across_the_same_verb(self):
        self.assertEqual(conjugate_like("بارگیری کردن", "کنید"), "بارگیری کنید")
        # نهاده شدن + بگیرد would be نهاده بگیرد -- refuse and keep the citation form.
        self.assertEqual(conjugate_like("نهاده شدن", "بگیرد"), "نهاده شدن")


class RegionTest(unittest.TestCase):
    def test_code_and_links_are_off_limits(self):
        text = (
            "سیستم را ببینید\n\n"
            "```bash\nسیستم\n```\n\n"
            "و `سیستم` و https://example.com/سیستم را نه.\n"
        )
        findings = make_scanner().scan(text)
        self.assertEqual(len(findings), 1, [f.surface for f in findings])
        self.assertEqual(findings[0].line, 1)

    def test_a_blocked_neighbour_does_not_hide_the_word_before_it(self):
        """A wide window may reach into code; the narrow one must still run.

        Regression: ``فایل`` immediately before an inline-code span went
        unreported, while the same word was replaced two lines earlier.
        """
        findings = make_scanner().scan("آن را در فایل `.env` بگذارید و سیستم را ببینید")
        self.assertEqual([f.entry.word for f in findings], ["فایل", "سیستم"])

    def test_quotations_are_never_touched(self):
        """A blockquote is someone else's words; rewriting it misquotes them."""
        findings = make_scanner().scan("سیستم ما\n\n> این سیستم خوب است\n")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].line, 1)

    def test_plain_text_mode_ignores_markdown_syntax(self):
        text = "این `سیستم` است"
        self.assertTrue(protected_regions(text, markdown=True))
        self.assertFalse(protected_regions(text, markdown=False))


class ScannerTest(unittest.TestCase):
    def test_finds_and_inflects(self):
        findings = make_scanner().scan(f"فایل{ZWNJ}ها را ببینید")
        self.assertEqual(findings[0].entry.word, "فایل")
        self.assertEqual(findings[0].best.text, f"پرونده{ZWNJ}ها")

    def test_compound_verb_keeps_the_writers_inflection(self):
        findings = make_scanner().scan("آن را دانلود کنید")
        self.assertEqual(findings[0].surface, "دانلود کنید")
        self.assertEqual(findings[0].best.text, "بارگیری کنید")

    def test_longest_match_wins(self):
        findings = make_scanner().scan("یک آنتی اسید بخر")
        self.assertEqual(findings[0].surface, "آنتی اسید")

    def test_curated_entry_hides_the_lexicons_wrong_sense(self):
        """سرور is server here; offering شادمانی would wreck the sentence."""
        findings = make_scanner().scan("روی سرور نصب کنید")
        texts = [s.text for s in findings[0].suggestions]
        self.assertEqual(texts, ["کارساز"])
        self.assertFalse(findings[0].ambiguous)

    def test_multi_sense_words_are_flagged_for_a_decision(self):
        findings = make_scanner().scan("این استرس زیاد است")
        self.assertTrue(findings[0].ambiguous)

    def test_topic_reorders_senses(self):
        plain = make_scanner().scan("این استرس زیاد است")[0]
        mech = make_scanner(topic="مکانیک").scan("این استرس زیاد است")[0]
        self.assertEqual(plain.best.base, "دلهره")
        self.assertEqual(mech.best.base, "تنش")

    def test_protected_terms_are_left_alone(self):
        scanner = make_scanner(domains=["tech"], curated={})
        self.assertEqual(scanner.scan("این الگوریتم درست است"), [])

    def test_naturalised_words_need_the_pure_level(self):
        self.assertEqual(make_scanner(curated={}).scan("این کتاب خوب است"), [])
        self.assertTrue(make_scanner(level="pure", curated={}).scan("این کتاب خوب است"))

    def test_curation_follows_a_noun_into_its_compound_verb(self):
        """دانلود is curated, so دانلود کردن is settled too -- and inflected."""
        scanner = make_scanner(level="safe", curated={"دانلود": ["بارگیری"]})
        findings = scanner.scan("آن را دانلود کنید")
        self.assertEqual(findings[0].level, "curated")
        self.assertEqual(findings[0].best.text, "بارگیری کنید")

    def test_safe_level_offers_only_curated_words(self):
        findings = make_scanner(level="safe").scan("سیستم روی سرور است")
        self.assertEqual([f.entry.word for f in findings], ["سرور"])


class ApplyTest(unittest.TestCase):
    def test_apply_rewrites_spans_without_shifting_the_rest(self):
        text = f"فایل{ZWNJ}ها را روی سرور بگذارید"
        scanner = make_scanner()
        findings = scanner.scan(text)
        chosen = [(f, f.best.text) for f in findings if f.level == "curated"]
        out = apply_findings(text, chosen)
        self.assertIn("کارساز", out)
        self.assertIn(f"فایل{ZWNJ}ها", out)  # untouched: not curated

    def test_offsets_survive_multiple_replacements(self):
        text = "سیستم و فایل و سرور"
        scanner = make_scanner()
        findings = scanner.scan(text)
        out = apply_findings(text, [(f, f.best.text) for f in findings])
        self.assertEqual(out, "سامانه و پرونده و کارساز")


class ShippedDataTest(unittest.TestCase):
    """Guards against a data file being edited into an unusable state."""

    def setUp(self):
        try:
            self.lexicon = Lexicon.load()
        except FileNotFoundError:
            self.skipTest("lexicon.json not built")

    def test_lexicon_is_populated_and_attributed(self):
        self.assertGreater(len(self.lexicon), 15000)
        self.assertIn("pasbans.ir", self.lexicon.meta["source"]["url"])

    def test_every_entry_has_at_least_one_equivalent(self):
        self.assertTrue(all(entry.all_terms for entry in self.lexicon.entries))

    def test_every_curated_word_is_reachable(self):
        """A curated rule that the scanner can never match is dead weight.

        Some curated words are absent from Pasban, or left there as the
        placeholder ``در گزینش``; the lexicon has to absorb those before a scan
        can ever reach them.
        """
        from salsi.lexicon import DATA_DIR, load_curated

        curated = load_curated(DATA_DIR / "curated.tsv")
        widened = self.lexicon.with_curated(curated)
        unreachable = [key for key in curated if key not in widened.by_key]
        self.assertEqual(unreachable, [])

    def test_curated_words_survive_a_real_scan(self):
        """End to end: every curated word is found in a sentence built from it."""
        from salsi.lexicon import DATA_DIR, load_curated

        curated = load_curated(DATA_DIR / "curated.tsv")
        scanner = Scanner(self.lexicon, Guards.load(), curated, ScanOptions(level="safe"))
        missed = [
            rule.word
            for rule in curated.values()
            if not scanner.scan(f"این {rule.word} است")
        ]
        self.assertEqual(missed, [], f"curated words a scan cannot find: {missed[:5]}")


if __name__ == "__main__":
    unittest.main()
