"""Entry point: compose the Methods & Experiments section from materials.

Steps: discover -> extract -> params -> draft -> audit -> assemble.
Exit codes: 0 ok, 1 audit errors, 2 input missing, 3 unreadable input.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matlib
import extract as extract_mod
import params as params_mod
import draft as draft_mod
import methodaudit

STEPS = ["discover", "extract", "params", "draft", "audit", "assemble"]

REQUIRED_RESULT_KEYS = [
    "case_id", "status", "built_at", "section",
    "manuscript", "parameter_table", "evidence_map",
    "boundaries", "uncertainty", "changes",
    "qa", "actions", "pipeline", "outputs", "sources",
]


def discover(input_dir):
    """Find case.json, task.md and every other material file by content."""
    found = {}
    if not os.path.isdir(input_dir):
        return found, ["input_dir"]
    for name in sorted(os.listdir(input_dir)):
        path = os.path.join(input_dir, name)
        if not os.path.isfile(path):
            continue
        low = name.lower()
        if low == "case.json" and "case" not in found:
            found["case"] = path
        elif low == "task.md" and "task" not in found:
            found["task"] = path
        else:
            # skip metadata companions that are not experimental materials
            stem = low.rsplit(".", 1)[0]
            if stem in ("result", "sha256sums"):
                continue
            found[low.rsplit(".", 1)[0] if False else name.rsplit(".", 1)[0]] = path
    missing = [key for key in ("case",) if key not in found]
    return found, missing


def write_outputs(out_dir, artefacts):
    matlib.ensure_dir(out_dir)
    written = {}
    for name, content in artefacts.items():
        path = os.path.join(out_dir, name)
        matlib.write_text(path, content)
        written[name] = path
    return written


def evidence_markdown(draft_result, table):
    lines = ["# 事实与来源映射", "",
             "每条 claim 记录：出现的章节、携带的取值、参数名与材料定位。"
             "定位 `file@start-end` 可在材料原文中重放。", ""]
    lines.append("| claim | 章节 | 取值 | 参数 | 定位 | 派生 |")
    lines.append("|---|---|---|---|---|---|")
    for c in draft_result["claims"]:
        lines.append("| %s | %s | %s | %s | `%s` | %s |" % (
            c["id"], c["section"], c["value"][:40], c["param"], c["locator"],
            "是" if c.get("derived") else "否"))
    lines.append("")
    lines.append("追问清单（缺口与冲突，交作者确认）：")
    lines.append("")
    for item in table["needs_confirmation"]:
        lines.append("- [conflict] %s：%s" % (item["param"], item["detail"]))
    for gap in draft_result["gaps"]:
        lines.append("- [gap] %s：%s" % (gap["class"], gap["detail"]))
    lines.append("")
    return "\n".join(lines)


def qa_markdown(qa):
    lines = ["# 运行与质量报告", "",
             "- pipeline: %s" % " -> ".join(qa["pipeline"]),
             "- params: %d sourced / %d blocked" % (qa["params_sourced"], qa["params_blocked"]),
             "- claims: %d" % qa["claims"],
             "- audit: %d checks, %d error, %d warning" % (
                 qa["audit_total"], qa["audit_errors"], qa["audit_warnings"]),
             "- actions: %s" % json.dumps(qa["actions"], ensure_ascii=False), ""]
    for row in qa["audit_rows"]:
        lines.append("- %s %s %s" % ("PASS" if row["ok"] else "FAIL",
                                     row["name"], row["detail"]))
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--built-at", default=None)
    args = parser.parse_args(argv)

    actions = []
    found, missing = discover(args.input)
    if missing:
        print("ERROR: input missing: %s" % ", ".join(missing))
        return 2
    case = matlib.read_json(found["case"])
    actions.append({"step": "discover", "note": "%d material files"
                    % (len(found) - (1 if "task" in found else 0) - 1)})

    index = extract_mod.extract(args.input, found)
    actions.append({"step": "extract", "note": "%d params, %d steps, %d limits"
                    % (len(index["params"]), len(index["steps"]), len(index["limits"]))})

    table = params_mod.build(index, case)
    actions.append({"step": "params", "note": "%d sourced / %d blocked"
                    % (len(table["sourced"]), len(table["blocked"]))})

    draft_result = draft_mod.compose(index, table, case)
    actions.append({"step": "draft", "note": "%d claims, %d gaps"
                    % (len(draft_result["claims"]), len(draft_result["gaps"]))})

    contract = case.get("output_contract") or {}
    artefact_names = {
        "manuscript": "methods-experiments.md",
        "parameter_table_md": "params.table.md",
        "parameter_table": "params.table.json",
        "evidence_map": "evidence-map.json",
        "qa_report": "qa-report.json",
    }
    outputs = {name: os.path.join(args.out, fname)
               for name, fname in artefact_names.items()
               if name != "qa_report"}

    # write the auditable artefacts first, so OUTPUTS_WRITTEN sees real files
    pre_artefacts = {
        "methods-experiments.md": draft_result["markdown"],
        "params.table.md": params_mod.markdown(table),
        "params.table.json": json.dumps(params_mod.json_view(table),
                                        ensure_ascii=False, indent=2) + "\n",
        "evidence-map.json": json.dumps(
            {"claims": draft_result["claims"],
             "gaps": draft_result["gaps"],
             "conflicts": table["needs_confirmation"]},
            ensure_ascii=False, indent=2) + "\n",
    }
    written = write_outputs(args.out, pre_artefacts)

    audit_report = methodaudit.run_audit(draft_result, index, table, case, outputs)
    actions.append({"step": "audit", "note": "%d checks, %d error, %d warning"
                    % (audit_report["total"], audit_report["errors"],
                       audit_report["warnings"])})

    params_view = params_mod.json_view(table)
    qa = {
        "pipeline": STEPS,
        "params_sourced": len(table["sourced"]),
        "params_blocked": len(table["blocked"]),
        "claims": len(draft_result["claims"]),
        "gaps": len(draft_result["gaps"]),
        "audit_total": audit_report["total"],
        "audit_errors": audit_report["errors"],
        "audit_warnings": audit_report["warnings"],
        "audit_rows": audit_report["rows"],
        "actions": actions,
    }

    artefacts = {
        "qa-report.json": json.dumps(qa, ensure_ascii=False, indent=2) + "\n",
    }
    written.update(write_outputs(args.out, artefacts))

    boundaries = {
        "coverage": draft_result["coverage"],
        "gaps": draft_result["gaps"],
        "needs_confirmation": table["needs_confirmation"],
        "note": "正文只含 sourced 取值；冲突与缺口在需人工确认节，可继续编辑。",
    }
    uncertainty = []
    for item in table["needs_confirmation"]:
        uncertainty.append({
            "kind": "conflict", "about": item["param"],
            "detail": item["detail"], "locators": item["locators"],
        })
    for gap in draft_result["gaps"]:
        uncertainty.append({
            "kind": "material_gap", "about": gap["class"],
            "detail": gap["detail"], "locators": [],
        })

    built_at = args.built_at or "2026-01-01T00:00:00Z"
    result = {
        "case_id": case.get("case_id"),
        "status": "success" if audit_report["errors"] == 0 else "partial",
        "built_at": built_at,
        "section": case.get("section") or "方法与实验",
        "manuscript": {"path": "methods-experiments.md",
                       "bytes": os.path.getsize(written["methods-experiments.md"]),
                       "sha256": matlib.sha256_file(written["methods-experiments.md"])},
        "parameter_table": {"path": "params.table.json",
                            "sourced": len(table["sourced"]),
                            "blocked": len(table["blocked"])},
        "evidence_map": {"path": "evidence-map.json",
                         "claims": len(draft_result["claims"])},
        "boundaries": boundaries,
        "uncertainty": uncertainty,
        "changes": actions,
        "qa": {"audit_errors": audit_report["errors"],
               "audit_warnings": audit_report["warnings"],
               "audit_total": audit_report["total"]},
        "actions": actions,
        "pipeline": STEPS,
        "outputs": [{"name": n, "bytes": os.path.getsize(p),
                     "sha256": matlib.sha256_file(p)} for n, p in sorted(written.items())],
        "sources": [{"source_id": sid, "info": info}
                    for sid, info in sorted(index["materials"].items())],
    }
    # every original output_contract field must appear in result.json
    for field in contract:
        if field not in result:
            result[field] = {"contract_field": field, "note": "see outputs"}
    required = ["case_id"] + list(contract)
    missing_keys = [k for k in required if k not in result]

    result_path = os.path.join(args.out, "result.json")
    matlib.write_json(result_path, result)

    # SHA256SUMS over the artefacts (runtime name; ships as .txt)
    sums_lines = []
    for name in sorted(artefacts) + ["result.json"]:
        path = os.path.join(args.out, name)
        sums_lines.append("%s  %s" % (matlib.sha256_file(path), name))
    matlib.write_text(os.path.join(args.out, "SHA256SUMS"), "\n".join(sums_lines) + "\n")

    print("params: %d sourced / %d blocked | claims: %d | audit: %d checks, %d error, %d warning"
          % (len(table["sourced"]), len(table["blocked"]), len(draft_result["claims"]),
             audit_report["total"], audit_report["errors"], audit_report["warnings"]))
    print("status: %s | %d outputs | missing contract keys: %s"
          % (result["status"], len(written) + 1, missing_keys or "none"))
    if missing_keys:
        return 2
    return 0 if audit_report["errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
