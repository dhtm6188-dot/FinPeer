"""Inspectable local evidence cards for the semantic reviewer."""
from .claims import TARGETS

LABELS = {
    "U": ("Increase", "增加"), "D": ("Decrease", "减少"), "F": ("Flat", "持平"),
    "X": ("No explicit direction", "没有明确方向"),
    "supported": ("Direction supported", "方向一致"),
    "conflict": ("Direction conflict · review", "方向不一致，需复核"),
    "insufficient": ("Insufficient evidence", "证据不足"),
}


def render(rows, lang="en"):
    def tr(en, zh):
        return zh if lang == "zh" else en

    def clean(value):
        return str(value).replace("<", "&lt;").replace("\n", " ").replace("[", "\\[").replace("!", "\\!")

    lines = [tr("# Annual report claim review", "# 年报陈述核查"), "",
             tr("A match only checks direction. Confirm reporting scope, wording and filing revisions before relying on a flag.",
                "仅核对金额变动方向。请先复核口径、措辞和文件版本，不能据此认定造假。")]
    for r in rows:
        label = tr(*LABELS[r["verdict"]])
        metric = TARGETS[r["target"]][0 if lang == "zh" else 1]
        lines.extend(["", f"## {clean(metric)} · {label}", "",
                      f"{clean(r['issuer'])} · {r['year']} · p. {r['page']}", "",
                      "> " + clean(r["text"]), "", tr("Reading", "陈述方向") + " · " + tr(*LABELS[r["direction"]])])
        ev = r.get("evidence")
        if ev:
            lines.extend(["", f"{clean(ev.get('scope'))} · {clean(ev.get('unit'))} · "
                          f"{clean(ev.get('prior_year'))} {clean(ev.get('prior'))} → "
                          f"{clean(ev.get('year'))} {clean(ev.get('current'))} · p. {clean(ev.get('page'))}"])
        b = r.get("bridge")
        if b:
            lines.extend(["", tr("Net cash flow change", "经营净现金流变动") +
                          f" {b['net_change']} CNY · p. {b['net_page']}", "",
                          tr("Item contribution", "本项目算术贡献") + f" {b['item_effect']} CNY · " +
                          tr("Other items combined", "其他项目合计") + f" {b['remaining_effect']} CNY"])
        if r["verdict"] == "conflict":
            lines.extend(["", tr("Check whether the sentence refers to a segment, collections of older debts, bills, or a different period.",
                                 "核对该表述是否仅涉及特定业务、旧款回收、票据或不同期间。")])
    return "\n".join(lines)+"\n"
