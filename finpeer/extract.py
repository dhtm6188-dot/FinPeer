"""Extract numeric rows from a text-based PDF or a text file using a local template."""
import argparse
import hashlib
import json
import re
from pathlib import Path

NUMBER = re.compile(r"-?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?%?")


def read_pages(path):
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return [p.extract_text() for p in PdfReader(path).pages]
    return path.read_text(encoding="utf-8").split("\f")


def row(text, label, count):
    """Only accept a unique row with exactly the expected number of cells."""
    matches = []
    for line in text.splitlines():
        parts = line.strip().split()
        if parts and parts[0] == label:
            matches.append(parts[1:])
    if len(matches) != 1 or len(matches[0]) != count:
        raise ValueError(f"Expected one row labeled {label!r} with {count} numeric columns. Check the source table.")
    if not all(NUMBER.fullmatch(v) for v in matches[0]):
        raise ValueError(f"Check the numeric format in row {label!r}.")
    return [v.replace(",", "").removesuffix("%") for v in matches[0]]


def extract(template, pages):
    case = {k: v for k, v in template.items() if k != "tables"}
    for key, table in template["tables"].items():
        data = dict(table.get("constants", {}))
        refs = []
        for n, label, fields in table["rows"]:
            if type(n) is not int or not 1 <= n <= len(pages):
                raise ValueError(f"Page {n} is out of range.")
            ref = f"{template['source']}:{n}"
            if ref not in refs:
                refs.append(ref)
            values = row(pages[n - 1], label, len(fields))
            for name, value in zip(fields, values):
                if name == "_":
                    continue
                if name.endswith("[]"):
                    data.setdefault(name[:-2], []).append(value)
                elif name in data:
                    raise ValueError(f"Duplicate field {name!r}.")
                else:
                    data[name] = int(value) if key == "units" else value
        case[key] = dict(data, pages=refs)
    return case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    parser.add_argument("document", type=Path)
    args = parser.parse_args()
    template = json.loads(args.template.read_text(encoding="utf-8"))
    data = extract(template, read_pages(args.document))
    data["sha256"] = hashlib.sha256(args.document.read_bytes()).hexdigest()
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
