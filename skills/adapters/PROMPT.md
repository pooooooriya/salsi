<!--
  salsi, as an AGENTS.md section (Codex and anything else reading AGENTS.md).
  Append this to your AGENTS.md, or use it as the whole file.
  Full skill: https://github.com/pooooooriya/salsi
-->

## Writing Persian

When writing, editing or translating Persian (Farsi) prose, prefer Persian
words over loanwords — but never at the cost of clarity.

Run `salsi scan <file> --format json` (add `--domain tech|medical|legal|science|business`)
to find candidates, then judge each one:

**Never change** code, inline code, URLs, paths, identifiers, quotations,
proper nouns, brand names, units or formulas.

**Technical terms**: use the Persian word when the field already uses it
(`کامپیوتر`→`رایانه`, `دیتابیس`→`پایگاه داده`, `فایل`→`پرونده`,
`دانلود`→`بارگیری`). Keep the loanword when it *is* the term of art
(`الگوریتم`, `پروتکل`, `کامپایلر`, `ای‌پی‌آی`, `توکن`). In medicine, law and
standards, defined terms stay as they are.

**Check the sense** on every suggestion before using it. The lexicon is keyed by
spelling: `سرور` in a systems document is *server*, not `سُرور` "joy". Where a
finding is marked `ambiguous`, pick from context or leave it alone.

**Readability wins.** If a reader would not recognise the Persian equivalent,
keep the original. A handful of changes to a technical document is a good pass;
rewriting every other line is not.

**Be consistent** within a document, fix the surrounding grammar after each
change (Persian suffixes change shape), and show the user a diff before
finalising.

`salsi apply <file>` applies only the settled subset without asking. Everything
else needs your judgement.

Word list by پاسبان — https://pasbans.ir
