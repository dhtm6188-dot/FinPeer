"""Build a static site. Only the public benchmark and reviewed assets are shipped."""
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from finpeer.claim_benchmark import load, score
from finpeer.claim_provider import CLOUD
from finpeer.claims import TARGETS, PATTERNS, PROMPT
from finpeer.claim_extract import LINES

VERSION = "6.5.438"
INTEGRITY = "vg8Pw1x+AFKy4AMDvhuWl5cOYV8d698UoEANoFFhc79hqXDnZQqnOXoxw3HG907WHOg1JYOvLhP756boddFxpA=="


def data():
    path = ROOT/"datasets"/"FinPeer-Claims"
    score(path)
    texts, refs, answers = (load(path, key) for key in ("claims", "reference", "predictions"))
    samples = [dict(id=i, text=t["claim_en"], target=t["target"], table=refs[i]["table_direction"],
                    reference=refs[i]["verdict"], luna=answers[i]["gpt-6-luna"],
                    flash=answers[i]["deepseek-flash"]) for i, t in texts.items()]
    models = {k: dict(url=v.endpoint, input=float(v.input_rate), output=float(v.output_rate))
              for k, v in CLOUD.items()}
    return dict(samples=samples, models=models, targets=TARGETS, patterns=PATTERNS,
                lines=LINES, prompt=PROMPT)


def build(output, source=None):
    output.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "style.css", "app.js", "engine.js", "mark.svg"):
        (output/name).write_bytes((ROOT/"web"/name).read_bytes())
    (output/"data.js").write_text("const FP = " + json.dumps(data(), ensure_ascii=False) + ";\n", encoding="utf-8")
    archive = (source.read_bytes() if source else
               urlopen(f"https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-{VERSION}.tgz", timeout=120).read())
    if base64.b64encode(hashlib.sha512(archive).digest()).decode() != INTEGRITY:
        raise ValueError("Unexpected PDF.js package")
    pdf = output/"pdfjs"
    pdf.mkdir(exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as package:
        for item in package:
            if not item.isfile():
                continue
            path = Path(item.name)
            if item.name in ("package/legacy/build/pdf.min.mjs", "package/legacy/build/pdf.worker.min.mjs",
                             "package/LICENSE"):
                dest = pdf/path.name
            elif path.parent.as_posix() in ("package/cmaps", "package/standard_fonts"):
                dest = pdf/path.parent.name/path.name
            else:
                continue
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(package.extractfile(item).read())


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
