"""Render a side-by-side replay from the published, anonymized predictions."""
from pathlib import Path

from .claim_benchmark import load, score, status
from .claim_report import LABELS
from .claims import TARGETS


def replay():
    folder = Path(__file__).resolve().parents[1] / "datasets" / "FinPeer-Claims"
    scores = score(folder)
    claims, refs, answers = (load(folder, k) for k in ("claims", "reference", "predictions"))
    models = {"gpt-6-luna": "GPT-6 Luna", "deepseek-flash": "DeepSeek Flash"}
    lines = [
        "# Two API models on the same annual reports", "",
        "Offline replay of 125 recorded comparisons from 66 FY2025 reports. "
        "No key or network connection is needed. Both models read masked Chinese text. "
        "The passages below are anonymized English paraphrases.", "",
        "| Model | Correct verdicts | Accuracy | Conflicts found | False alarms |",
        "|---|---:|---:|---:|---:|",
    ]
    for model, name in models.items():
        r = scores[model]
        lines.append(f"| {name} | {r['correct']}/{r['n']} | {r['correct']/r['n']:.1%} | "
                     f"{r['tp']}/{r['tp']+r['fn']} | {r['fp']}/{r['fp']+r['tn']} |")
    lines.extend(["", "A verdict can be supported, conflicting or insufficient. "
                  "Only two pairs were labeled as conflicts, one with ambiguous scope. "
                  "A single assistant labeled the sample. The figures measure agreement with those "
                  "readings and do not estimate fraud detection accuracy."])
    examples = [
        ("One sentence, two targets", ["F2764640782-operating", "F2764640782-purchases"],
         "Operating cash flow and payments both rose in the table. Only the payment explanation conflicts."),
        ("When the models disagree", ["F07863e4e93-purchases"],
         "Luna applied the fall in net cash flow to payments. Flash read the cause separately."),
        ("When scope matters", ["F682d5d6b1e-collections"],
         "Sales collections could refer to old invoices. Check the scope before acting on this flag."),
    ]
    for title, ids, note in examples:
        lines.extend(["", "## " + title, "", "> " + claims[ids[0]]["claim_en"], "",
                      "| Target | Table | GPT-6 Luna | DeepSeek Flash | Reference |",
                      "|---|---|---|---|---|"])
        for uid in ids:
            table = refs[uid]["table_direction"]
            row = [TARGETS[claims[uid]["target"]][1], LABELS[table][0]]
            for model in models:
                code = answers[uid][model]
                row.append(LABELS[code][0] + " · " + status(code, table))
            row.append(refs[uid]["verdict"])
            lines.append("| " + " | ".join(row) + " |")
        lines.extend(["", note, "", "Sample IDs " + ", ".join(f"`{i}`" for i in ids)])
    return "\n".join(lines) + "\n"
