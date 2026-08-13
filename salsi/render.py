"""Output formats.

``text``     -- for a person reading a terminal.
``json``     -- for an agent or another program; the canonical machine format.
``markdown`` -- for pasting a review into an issue or a pull request.
``diff``     -- unified diff of what ``--apply`` would change.
"""

from __future__ import annotations

import difflib
import json
from pathlib import Path

from .scan import Finding

BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
RESET = "\033[0m"


def _plain(text: str) -> str:
    return text


def as_json(findings: list[Finding], source: str, meta: dict | None = None) -> str:
    return json.dumps(
        {
            "source": source,
            "count": len(findings),
            "meta": meta or {},
            "findings": [f.to_dict() for f in findings],
        },
        ensure_ascii=False,
        indent=2,
    )


def as_text(findings: list[Finding], source: str, *, color: bool = True) -> str:
    paint = (lambda code, s: f"{code}{s}{RESET}") if color else (lambda code, s: s)
    if not findings:
        return paint(GREEN, f"{source}: چیزی برای جای‌گزینی پیدا نشد.")

    lines = [paint(BOLD, f"{source}  —  {len(findings)} یافته")]
    for finding in findings:
        marker = paint(GREEN, "✓") if finding.level == "curated" else paint(YELLOW, "?")
        head = f"  {marker} {paint(BOLD, finding.surface)}"
        where = paint(DIM, f"({finding.line}:{finding.column})")
        lines.append(f"{head} {where}")
        if finding.inflected:
            lines.append(paint(DIM, f"      ریشه: {finding.entry.word}"))
        for suggestion in finding.suggestions:
            label = f"  — {suggestion.label}" if suggestion.label else ""
            tag = paint(GREEN, " [امن]") if suggestion.curated else ""
            lines.append(f"      → {paint(CYAN, suggestion.text)}{tag}{paint(DIM, label)}")
        if finding.ambiguous:
            lines.append(paint(DIM, "      چند معنا دارد — با توجه به بافت برگزینید"))
        lines.append(paint(DIM, f"      … {finding.context} …"))
    return "\n".join(lines)


def as_markdown(findings: list[Finding], source: str) -> str:
    if not findings:
        return f"**{source}** — چیزی برای جای‌گزینی پیدا نشد."
    rows = [
        f"### {source} — {len(findings)} یافته",
        "",
        "| جا | واژه | پیشنهاد | سطح | معنا |",
        "| --- | --- | --- | --- | --- |",
    ]
    for f in findings:
        best = f.best
        level = "امن" if f.level == "curated" else "نیازمند داوری"
        rows.append(
            f"| {f.line}:{f.column} | `{f.surface}` | "
            f"{' / '.join(s.text for s in f.suggestions[:3])} | {level} | "
            f"{best.label if best else ''} |"
        )
    return "\n".join(rows)


def as_diff(original: str, rewritten: str, source: str) -> str:
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            rewritten.splitlines(keepends=True),
            fromfile=source,
            tofile=f"{source} (سالسی)",
        )
    )


def summarise(findings: list[Finding], path: Path | str) -> dict:
    curated = sum(1 for f in findings if f.level == "curated")
    return {
        "file": str(path),
        "findings": len(findings),
        "safe": curated,
        "needs_judgement": len(findings) - curated,
        "ambiguous": sum(1 for f in findings if f.ambiguous),
    }


__all__ = ["as_diff", "as_json", "as_markdown", "as_text", "summarise"]
