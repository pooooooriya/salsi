#!/usr/bin/env python3
"""Build the shipped lexicon from Pasban's official dataset release.

    python3 scripts/fetch_lexicon.py              # newest release
    python3 scripts/fetch_lexicon.py --tag 1785243692
    python3 scripts/fetch_lexicon.py --from pasban.json

Pasban publish their database themselves, under ODbL v1.0:

    https://github.com/keyaruga33/pasban_db

That release is the canonical source and the only one this project reads. It is
also the reason redistribution here is legitimate: ODbL permits copying and
adapting, provided the source is cited and any adapted database is offered
under ODbL too. Both conditions are met — see ATTRIBUTION.md and
salsi/data/LICENSE.

Rerun this whenever Pasban cut a new release; their `last_update` asset says
when that was.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from salsi.lexicon import LEXICON_PATH, Lexicon  # noqa: E402

REPO = "keyaruga33/pasban_db"
API = f"https://api.github.com/repos/{REPO}/releases"
ASSET = "pasban.json"

SOURCE = {
    "name": "Pasban / پاسبان",
    "url": "https://pasbans.ir",
    "dataset": f"https://github.com/{REPO}",
    "licence": "ODbL-1.0",
    "licence_url": "https://opendatacommons.org/licenses/odbl/1-0/",
    "note": (
        "Word list and Persian equivalents are the work of the Pasban project, "
        "published by them under the Open Database License v1.0. Redistributed "
        "here with attribution; the adapted database is offered under ODbL too. "
        "See ATTRIBUTION.md."
    ),
}


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "salsi/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def resolve_release(tag: str | None) -> dict:
    url = f"{API}/tags/{tag}" if tag else f"{API}/latest"
    return json.loads(_get(url))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="release tag; default is the newest")
    parser.add_argument("--from", dest="local", type=Path, help="use a local pasban.json")
    parser.add_argument("--out", type=Path, default=LEXICON_PATH)
    args = parser.parse_args(argv)

    if args.local:
        payload = json.loads(args.local.read_text(encoding="utf-8"))
        release_tag, published = f"local:{args.local.name}", None
    else:
        release = resolve_release(args.tag)
        release_tag = release["tag_name"]
        published = release.get("published_at")
        asset = next((a for a in release["assets"] if a["name"] == ASSET), None)
        if asset is None:
            names = ", ".join(a["name"] for a in release["assets"])
            print(f"release {release_tag} has no {ASSET} (assets: {names})", file=sys.stderr)
            return 1
        print(f"downloading {ASSET} from release {release_tag} …")
        payload = json.loads(_get(asset["browser_download_url"]).decode("utf-8"))

    # Pasban ship a flat {loanword: equivalents} object.
    pairs = list(payload.items()) if isinstance(payload, dict) else [
        (row["word"], row["definition"]) for row in payload
    ]

    lexicon = Lexicon.from_pairs(
        pairs,
        meta={
            "source": SOURCE,
            "release": release_tag,
            "released_at": published,
            "built": date.today().isoformat(),
            "rows_in_source": len(pairs),
        },
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(lexicon.to_payload(), ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    dropped = len(pairs) - len(lexicon)
    print(f"wrote {args.out}  ({args.out.stat().st_size / 1_000_000:.1f} MB)")
    print(f"  source rows    {len(pairs):,}  (release {release_tag})")
    print(f"  usable entries {len(lexicon):,}")
    if dropped:
        print(f"  skipped        {dropped:,} with no decided equivalent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
