#!/usr/bin/env python3
"""Regenerate the skill's offline word table from ``curated.tsv``.

    python3 scripts/build_reference.py

The table is what an agent falls back to when the ``salsi`` CLI is not
installed -- on claude.ai, in a sandbox, wherever a shell is not available. It
is generated rather than hand-written so the two can never drift apart.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from salsi.lexicon import DATA_DIR, load_curated  # noqa: E402

OUT = ROOT / "skills" / "salsi" / "reference" / "core-words.md"

HEADER = """# Settled replacements

Generated from `salsi/data/curated.tsv` — do not edit by hand; run
`python3 scripts/build_reference.py`.

These are the replacements considered settled: a Persian reader recognises
them, they carry one meaning, and they are safe to apply without a case-by-case
decision. They are the *only* thing `salsi apply` will change on its own.

Use this table when the `salsi` CLI is unavailable. It is a small fraction of
the full lexicon ({total:,} entries) — for anything not listed here, you need
the CLI or you should leave the word alone.

Everything here comes from the Pasban dictionary (<https://pasbans.ir>), except
where a note marks a deliberate departure.

| واژهٔ بیگانه | برابر پارسی | یادداشت |
| --- | --- | --- |
"""


def main() -> int:
    curated_path = DATA_DIR / "curated.tsv"
    rows: list[tuple[str, str, str]] = []
    for line in curated_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "\t" not in line:
            continue
        body, _, comment = line.partition("#")
        word, _, equivalents = body.partition("\t")
        rows.append((word.strip(), equivalents.strip(), comment.strip()))

    try:
        from salsi.lexicon import Lexicon

        total = len(Lexicon.load())
    except Exception:
        total = 0

    lines = [HEADER.format(total=total).rstrip("\n")]
    for word, equivalents, comment in rows:
        lines.append(f"| {word} | {equivalents} | {comment} |")
    lines.append("")
    # Spelling variants (هلیکوپتر / هلی‌کوپتر) share one key, so the row
    # count and the rule count legitimately differ.
    lines.append(f"_{len(rows)} rows, {len(load_curated(curated_path))} distinct words._")
    lines.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT} ({len(rows)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
