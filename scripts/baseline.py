"""Naive baseline for comparison: template the section straight from config keys.

This mimics "fill-in-the-blank" section generation: it reads the config file,
dumps a few values into a fixed paragraph, and skips everything else. The
comparison table shows what the audited pipeline adds: traceable values,
repro checklist, quoted limitations, explicit gaps.
"""

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matlib
import methodaudit
from run_all import discover


def naive_section(input_dir):
    """A plausible-looking but unprovenanced section, like a plain template."""
    found, _ = discover(input_dir)
    config_text = ""
    for sid, path in found.items():
        if sid.lower().endswith((".yaml", ".yml")):
            config_text = matlib.read_text(path)
            break
    cfg = {}
    for line in config_text.split("\n"):
        m = re.match(r"^\s*([A-Za-z_]\w*):\s*([^#]+)$", line)
        if m and m.group(2).strip():
            cfg[m.group(1)] = m.group(2).strip()
    lines = ["# 方法与实验", "",
             "本文使用 GAT 模型，隐藏维度 %s，训练 %s 轮，使用 AdamW 优化器，"
             "学习率 %s。" % (cfg.get("hidden_dim", "?"), cfg.get("max_epochs", "?"),
                              cfg.get("lr", "?")),
             "数据集划分为常见比例，预处理后用于训练、验证与测试。",
             "与强基线比较，结果更好。实验在单卡 GPU 上完成。",
             "本方法可能存在一定局限，未来工作将进一步研究。",
             ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", default=None)
    parser.add_argument("--work", required=True)
    args = parser.parse_args(argv)

    found, missing = discover(args.input)
    if missing:
        print("input missing: %s" % missing)
        return 2
    case = matlib.read_json(found["case"])

    import extract as extract_mod
    import params as params_mod
    import draft as draft_mod

    index = extract_mod.extract(args.input, found)
    table = params_mod.build(index, case)
    draft_result = draft_mod.compose(index, table, case)

    naive = {"markdown": naive_section(args.input), "claims": [],
             "coverage": {}, "gaps": []}
    rep_naive = methodaudit.run_audit(naive, index, table, case, {})
    rep_full = methodaudit.run_audit(draft_result, index, table, case, {})

    rows = [
        ("sourced param rows used", 0, len(table["sourced"])),
        ("claims with resolvable locator", 0, len(draft_result["claims"])),
        ("audit errors", rep_naive["errors"], rep_full["errors"]),
        ("repro checklist items", 0,
         sum(1 for r in rep_full["rows"] if r["name"] == "REPRO_COMPLETE" and r["ok"])),
        ("material-quoted limitations", 0,
         sum(1 for l in draft_result["markdown"].split("\n")
             if l.startswith("- 材料 `"))),
        ("explicit gaps / confirmations", 0,
         len(draft_result["gaps"]) + len(table["needs_confirmation"])),
    ]
    lines = ["| metric | naive template | this pipeline |", "|---|---|---|"]
    for name, a, b in rows:
        lines.append("| %s | %s | %s |" % (name, a, b))
    print("\n".join(lines))

    matlib.ensure_dir(args.work)
    matlib.write_json(os.path.join(args.work, "baseline.json"),
                      {"rows": rows, "naive_errors": rep_naive["errors"],
                       "full_errors": rep_full["errors"]})
    return 0


if __name__ == "__main__":
    sys.exit(main())
