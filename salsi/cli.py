"""``salsi`` — command line interface.

    salsi scan article.md                 # what could be more Persian?
    salsi scan article.md --format json   # same, for an agent to read
    salsi apply article.md                # rewrite the settled ones only
    salsi lookup سیستم                    # what does Pasban offer?
    salsi domains                         # which protection profiles exist
    salsi serve                           # local web UI (http://127.0.0.1:8765)

The default level is ``standard``: skip words already naturalised in everyday
Persian, skip protected terminology, offer everything else. ``--level safe``
narrows it to the curated list; ``--level pure`` opens it to full سره‌نویسی.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .guards import Guards, available_domains
from .lexicon import DATA_DIR, Lexicon, load_curated
from .render import as_diff, as_json, as_markdown, as_text, summarise
from .scan import LEVELS, ScanOptions, Scanner, apply_findings

CURATED_PATH = DATA_DIR / "curated.tsv"
MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdx", ".rst"}


def build_scanner(args: argparse.Namespace) -> Scanner:
    lexicon = Lexicon.load(args.lexicon)
    guards = Guards.load(
        args.domain,
        extra_files=[Path(p) for p in (args.protect_file or [])],
        extra_words=args.protect or [],
    )
    curated = load_curated(CURATED_PATH) if not args.no_curated else {}
    return Scanner(
        lexicon,
        guards,
        curated,
        ScanOptions(
            level=args.level,
            topic=args.topic,
            markdown=True,
            max_suggestions=args.max_suggestions,
        ),
    )


def read_source(target: str) -> tuple[str, str]:
    """Return ``(text, label)`` for a path or for ``-`` meaning stdin."""
    if target == "-":
        return sys.stdin.read(), "<stdin>"
    path = Path(target)
    return path.read_text(encoding="utf-8"), str(path)


def _is_markdown(label: str) -> bool:
    return Path(label).suffix.lower() in MARKDOWN_SUFFIXES or label == "<stdin>"


# -- commands --------------------------------------------------------------


def cmd_scan(args: argparse.Namespace) -> int:
    scanner = build_scanner(args)
    total = 0
    summaries = []
    for target in args.files:
        text, label = read_source(target)
        scanner.options.markdown = _is_markdown(label)
        findings = scanner.scan(text)
        total += len(findings)
        summaries.append(summarise(findings, label))
        if args.format == "json":
            print(as_json(findings, label, scanner.lexicon.meta))
        elif args.format == "markdown":
            print(as_markdown(findings, label))
        else:
            print(as_text(findings, label, color=sys.stdout.isatty() and not args.no_color))
    if args.format == "text" and len(args.files) > 1:
        print()
        for item in summaries:
            print(f"  {item['file']}: {item['findings']} یافته "
                  f"({item['safe']} امن، {item['needs_judgement']} نیازمند داوری)")
    return 1 if (total and args.strict) else 0


def cmd_apply(args: argparse.Namespace) -> int:
    scanner = build_scanner(args)
    for target in args.files:
        text, label = read_source(target)
        scanner.options.markdown = _is_markdown(label)
        findings = scanner.scan(text)
        # Only settled replacements are ever applied without a human. Anything
        # that needs judgement is reported and left alone -- that is the whole
        # contract of this command.
        chosen = [
            (f, f.best.text)
            for f in findings
            if f.level == "curated" and f.best is not None
        ]
        skipped = len(findings) - len(chosen)
        rewritten = apply_findings(text, chosen)

        if args.diff or target == "-":
            sys.stdout.write(as_diff(text, rewritten, label) if args.diff else rewritten)
        elif rewritten != text:
            Path(target).write_text(rewritten, encoding="utf-8")
        print(
            f"{label}: {len(chosen)} جای‌گزینی انجام شد، "
            f"{skipped} مورد برای داوری باقی ماند",
            file=sys.stderr,
        )
    return 0


def cmd_lookup(args: argparse.Namespace) -> int:
    lexicon = Lexicon.load(args.lexicon)
    curated = load_curated(CURATED_PATH)
    from .normalize import collapse

    for word in args.words:
        entries = lexicon.lookup(word)
        if not entries:
            print(f"{word}: در واژه‌نامه نیست")
            continue
        for entry in entries:
            print(f"\n{entry.word}")
            if collapse(entry.word) in curated:
                print(f"  ✓ سطح امن: {'، '.join(curated[collapse(entry.word)].terms)}")
            for sense in entry.senses:
                label = f"  [{sense.label()}]" if sense.label() else ""
                print(f"  • {'، '.join(sense.terms)}{label}")
    return 0


def cmd_domains(args: argparse.Namespace) -> int:
    guards = Guards.load(args.domain)
    print("حوزه‌های در دسترس:", "، ".join(available_domains()))
    print(f"بارگذاری‌شده: {'، '.join(guards.domains)}")
    print(f"  {len(guards.protected)} واژهٔ محافظت‌شده")
    print(f"  {len(guards.naturalized)} واژهٔ جاافتاده (با --level pure باز می‌شوند)")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    lexicon = Lexicon.load(args.lexicon)
    curated = load_curated(CURATED_PATH)
    source = lexicon.meta.get("source", {})
    print(f"salsi {__version__}")
    print(f"  واژه‌نامه      {len(lexicon):,} سرواژه، ساخته‌شده در {lexicon.meta.get('built','?')}")
    print(f"  سطح امن       {len(curated):,} ردیف")
    print(f"  خاستگاه داده  {source.get('name','?')} — {source.get('url','?')}")
    return 0


# -- parser ----------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--lexicon", default=None, help="مسیر lexicon.json دیگر")
    common.add_argument(
        "--level",
        choices=LEVELS,
        default="standard",
        help="safe: فقط فهرست امن | standard (پیش‌فرض) | pure: سره‌نویسی کامل",
    )
    common.add_argument(
        "--domain",
        action="append",
        choices=available_domains(),
        help="حوزهٔ محافظت‌شده؛ تکرارپذیر (tech, medical, legal, ...)",
    )
    common.add_argument("--topic", default=None, help="موضوع متن، برای گزینش معنای درست")
    common.add_argument("--protect", action="append", help="واژهٔ محافظت‌شدهٔ افزوده")
    common.add_argument("--protect-file", action="append", help="پروندهٔ واژه‌های محافظت‌شده")
    common.add_argument("--no-curated", action="store_true", help="فهرست امن را نادیده بگیر")
    common.add_argument("--max-suggestions", type=int, default=4)

    parser = argparse.ArgumentParser(prog="salsi", description=__doc__)
    parser.add_argument("--version", action="version", version=f"salsi {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", parents=[common], help="یافتن وام‌واژه‌ها")
    scan.add_argument("files", nargs="+", help="پرونده‌ها، یا - برای ورودی استاندارد")
    scan.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    scan.add_argument("--strict", action="store_true", help="اگر چیزی یافت شد، کد خطا بده")
    scan.add_argument("--no-color", action="store_true")
    scan.set_defaults(func=cmd_scan)

    apply_cmd = sub.add_parser(
        "apply", parents=[common], help="جای‌گزینی خودکارِ فقط ردیف‌های امن"
    )
    apply_cmd.add_argument("files", nargs="+")
    apply_cmd.add_argument("--diff", action="store_true", help="به‌جای نوشتن، diff نشان بده")
    apply_cmd.set_defaults(func=cmd_apply)

    lookup = sub.add_parser("lookup", parents=[common], help="جست‌وجوی یک واژه")
    lookup.add_argument("words", nargs="+")
    lookup.set_defaults(func=cmd_lookup)

    domains = sub.add_parser("domains", parents=[common], help="فهرست حوزه‌های محافظت")
    domains.set_defaults(func=cmd_domains)

    info = sub.add_parser("info", parents=[common], help="وضعیت نصب و داده")
    info.set_defaults(func=cmd_info)

    from .web import build_serve_parser

    build_serve_parser(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:
        return 0


if __name__ == "__main__":
    sys.exit(main())
