<div align="center">

<img src="docs/logo.svg" width="104" height="104" alt="salsi">

# سالسی · salsi

### Write more Persian. Break nothing.

بسی رنج بردم در این **سال سی**<br>
عجم زنده کردم بدین پارسی<br>
<sub>*"I laboured much these thirty years; I revived the Persians with this Persian."* — Ferdowsi</sub>

[![tests](https://github.com/pooooooriya/salsi/actions/workflows/ci.yml/badge.svg)](https://github.com/pooooooriya/salsi/actions/workflows/ci.yml)
[![code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![data: ODbL](https://img.shields.io/badge/data-ODbL--1.0-2ea043.svg)](salsi/data/LICENSE)

**[Website](https://pooooooriya.github.io/salsi/)** · [فارسی](README.md) · [Attribution](ATTRIBUTION.md) · [Pasban](https://pasbans.ir)

</div>

---

A skill for AI assistants (Claude, Codex, Cursor, …) and a command-line tool
that finds loanwords in Persian prose and offers Persian equivalents —
**without touching technical terminology, proper nouns or code.**

The word list is the work of **[Pasban](https://pasbans.ir)**, used under the
[ODbL](https://opendatacommons.org/licenses/odbl/1-0/) licence they publish it under.

```bash
git clone https://github.com/pooooooriya/salsi && cd salsi && ./install.sh
```

No `pip` required: every skill it installs carries the engine and **all 20,071
Pasban words** with it. Python 3.10 is the only requirement.

```
$ salsi scan article.md --domain tech

  ✓ سیستم (1:18)
      → سامانه [safe]
  ✓ سرور (3:37)
      → کارساز [safe]
  ? کانفیگ (4:1)
      → پیکربندی
  ✓ دانلود کنید (4:11)
      → بارگیری کنید [safe]
```

It said nothing about the fenced code, the inline code, the URLs, or
`الگوریتم` — because none of those should change.

---

## Why this is harder than a find-and-replace

Word-for-word dictionary substitution wrecks Persian text. Real examples from
this very lexicon:

| In the text | Naive replacement | What went wrong |
|---|---|---|
| `سرور` in a systems document | **شادمانی** ("joy") | The dictionary keys on spelling; `سُرور` and `server` are written identically |
| `کیبورد` | **تخته‌مدنگ** | Correct, and unrecognisable |
| `الگوریتم` | **روال‌واره** | It is the term of art; translating it makes the text less precise |
| `فایل‌ها` → `پرونده‌ها` ✅ but `خانه‌ای` → `سرایای` ❌ | | Persian suffixes change shape with the new stem |
| `دانلود کنید` | **بارگیری کردن** | The writer's inflection has to survive, not the infinitive |

So the project has three layers that catch exactly these:

**1. A matcher that understands Persian** — ZWNJ, Arabic letter variants,
diacritics, inflectional suffixes, multi-word entries and compound verbs.
`فایل‌هایمان`, `فایل ها` and `فایلها` all reach the same headword, and the
suffix is *rebuilt* for the replacement (`خانه` + indefinite is `خانه‌ای`, but
`کتاب` + indefinite is `کتابی`).

**2. Guard layers** — non-prose regions (code fences, inline code, URLs, HTML
tags, LaTeX, front matter) and protected vocabulary by domain
(`tech`, `medical`, `legal`, `science`, `business`).

**3. Three explicit levels**, because "more Persian" is not a single number:

| Level | Offers | For |
|---|---|---|
| `safe` | Only the 119 settled replacements | Automation, CI, anything you cannot review |
| `standard` (default) | Everything except naturalised and protected words | Normal editing with review |
| `pure` | All 20,071 headwords | سره‌نویسی, only on request |

Only `safe` ever runs without a human. The rest are **suggestions**, not
decisions.

---

## The skill

The real deliverable is
[`skills/salsi/SKILL.md`](skills/salsi/SKILL.md): **judgement**
instructions for an AI assistant — when to replace, when not to, and why.

```bash
./install.sh            # detects what you have and asks
./install.sh --list     # just report
./install.sh claude cursor
```

| Tool | Destination |
|---|---|
| Claude Code | `~/.claude/skills/salsi/` or a project's `.claude/skills/` |
| Claude.ai / Desktop | upload the folder in Settings |
| Codex | appended to `AGENTS.md` |
| Cursor | `.cursor/rules/salsi.mdc` |
| Windsurf / Cline / Continue / Zed | files under `skills/adapters/` |
| Anything else | paste `skills/adapters/PROMPT.md` into the system prompt |

Every install is **self-contained**: `bin/salsi` inside the skill folder, with
the whole lexicon. Where an assistant cannot run commands at all, it falls back
to the 119-row table in `reference/core-words.md` and is told to say that it is
working without the full dictionary.

---

## CLI

```bash
salsi scan article.md                   # --format text|json|markdown
salsi scan article.md --domain tech --topic "رایانه"
salsi apply article.md --diff           # settled replacements only
salsi lookup سرور                       # what Pasban offers, and in which sense
salsi domains
salsi info
salsi serve                             # local web UI → http://127.0.0.1:8765
```

`serve` opens a small RTL editor: paste text, scan, accept/reject each hit,
then apply. No extra dependencies — stdlib HTTP only.

As a CI or pre-commit check:

```bash
salsi scan docs/**/*.md --level safe --strict
```

JSON is the canonical machine format: every finding carries `level`,
`ambiguous`, its exact position, and a **sense** label per suggestion — which is
what an agent must read to avoid turning `سرور` into `شادمانی`.

---

## Layout

```
salsi/          engine: normalize, morphology, lexicon, guards, scan
  data/              lexicon.json (Pasban's words) + curated.tsv + protection lists
skills/
  salsi/       the skill and its references
  adapters/          AGENTS.md, cursor rule, generic prompt
examples/            a before/after sample
scripts/             reference-table builder
tests/               32 tests
```

```bash
python3 -m unittest discover tests
```

---

## Contributing

The most valuable contribution is not code but the **word lists** —
[CONTRIBUTING.md](CONTRIBUTING.md) states the exact boundary of each.

If a word is missing or wrong in the dictionary itself, tell
[Pasban](https://t.me/PasbanParsi); that is where it comes from.

## Licence

| What | Licence |
|---|---|
| The سالسی software | [MIT](LICENSE) |
| `salsi/data/**` (a derived database of Pasban's dataset) | [ODbL v1.0](salsi/data/LICENSE) |
| Text you write with سالسی | a "Produced Work" — needs the Pasban attribution only |

The lexicon is built from **Pasban's own release**:

```bash
python3 scripts/fetch_lexicon.py     # newest release
```

Every ODbL condition — attribute, share-alike, keep open — is met;
[ATTRIBUTION.md](ATTRIBUTION.md) shows exactly how.
