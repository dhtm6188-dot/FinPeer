"""Render a local JSON case as a Markdown report."""
import argparse
import json
from pathlib import Path

from .core import render


def main():
    parser = argparse.ArgumentParser(prog="finpeer", description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--lang", choices=("en", "zh"), default="en",
                        help="Report language (default: en)")
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding="utf-8"))
        report = render(case, lang=args.lang)
    except KeyError as error:
        parser.error(f"Missing case field or source {error}")
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(report, end="")


if __name__ == "__main__":
    main()
