"""Create a translation brief or review a translated book locally."""
import argparse
import json
from pathlib import Path
import sys

from .epub import read_epub
from .reader import render
from .review import compare, load_candidate, prepare


def main(args=None):
    cli = argparse.ArgumentParser(prog="yakubun")
    sub = cli.add_subparsers(dest="action", required=True)
    pack = sub.add_parser("prepare", help="Write a JSON packet for an editor or model")
    pack.add_argument("source", type=Path)
    pack.add_argument("--to", default="ru", help="Target language code")
    review = sub.add_parser("review", help="Compare an EPUB with a translation")
    review.add_argument("source", type=Path)
    review.add_argument("candidate", type=Path, help="Aligned EPUB or completed JSON packet")
    for parser in (pack, review):
        parser.add_argument("-o", type=Path, required=True, help="New output file")
    ns = cli.parse_args(args)
    flagged = 0
    try:
        book = read_epub(ns.source)
        if ns.action == "prepare":
            data = json.dumps(prepare(book, ns.to), ensure_ascii=False, indent=2)
        else:
            target, notes, lang = load_candidate(book, ns.candidate)
            rows = list(compare(book, target))
            data = render(rows, notes, lang)
            for key, _, _, _, flags in rows:
                if flags:
                    print(key, ", ".join(flags), file=sys.stderr)
                    flagged += 1
            print(f"{len(rows)} blocks · {flagged} flagged · meaning requires editorial review")
        with ns.o.open("x", encoding="utf-8") as output:
            output.write(data + "\n")
        print(ns.o)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"yakubun: {exc}", file=sys.stderr)
        return 2
    return int(bool(flagged))


if __name__ == "__main__":
    sys.exit(main())
