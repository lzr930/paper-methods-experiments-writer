"""Self-check: replay the audit on a fresh run, then prove it resists tampering.

    python scripts/selfcheck.py --input examples/demo-case/input \
        --work .t/selfcheck --out examples/demo-case/output

Part 1 replays every audit check on a fresh pipeline run — the committed
example must audit clean. Part 2 applies tampers (fabricated values, stripped
checklist, corrupted locators, boilerplate limitations, ...) and requires the
audit to catch each one. Exit 0 only when replay is clean and every tamper is
caught.
"""

import argparse
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import matlib
import extract as extract_mod
import params as params_mod
import draft as draft_mod
import methodaudit
from run_all import discover


def fresh_run(input_dir):
    found, missing = discover(input_dir)
    if missing:
        raise SystemExit("input missing: %s" % missing)
    case = matlib.read_json(found["case"])
    index = extract_mod.extract(input_dir, found)
    table = params_mod.build(index, case)
    draft_result = draft_mod.compose(index, table, case)
    return case, index, table, draft_result


def audit_of(case, index, table, draft_result):
    report = methodaudit.run_audit(draft_result, index, table, case, {})
    return report


def checks(case, index, table, draft_result):
    results = []

    def expect(name, ok, detail=""):
        results.append((name, bool(ok), detail))
        print("%s %-34s %s" % ("PASS" if ok else "FAIL", name, detail))
        return ok

    # part 1: replay on the fresh run
    report = audit_of(case, index, table, draft_result)
    expect("replay: fresh audit clean", report["errors"] == 0,
           "%d checks, %d error" % (report["total"], report["errors"]))
    expect("replay: check count stable", report["total"] >= 15,
           "%d checks" % report["total"])

    md = draft_result["markdown"]

    def tampered(**changes):
        idx = copy.deepcopy(index)
        tab = copy.deepcopy(table)
        dr = copy.deepcopy(draft_result)
        if "markdown" in changes:
            dr["markdown"] = changes["markdown"](dr["markdown"])
        if "index" in changes:
            changes["index"](idx)
        if "table" in changes:
            changes["table"](tab)
        return dr, idx, tab

    # part 2: tampers — the audit must catch each one
    t = tampered(markdown=lambda m: m.replace(
        "材料冲突与缺口显式标注。", "材料冲突与缺口显式标注。本方法学习率 0.0009。", 1))
    rep = audit_of(case, index, table, t[0])
    expect("tamper: fabricated lr 0.0009 caught",
           any(r["name"] == "NUMBERS_TRACED" and not r["ok"] for r in rep["rows"]))

    t = tampered(markdown=lambda m: m.split("### 复现清单")[0] + "## 3.7 需人工确认\n")
    rep = audit_of(case, index, table, t[0])
    expect("tamper: stripped repro checklist caught",
           any(r["name"] == "REPRO_COMPLETE" and not r["ok"] for r in rep["rows"]))

    def boiler(m):
        lines = m.split("\n")
        out, done = [], False
        for line in lines:
            if line.startswith("- 材料 `"):
                out.append("- 可能存在一定局限，未来工作将进一步研究。")
                done = True
            else:
                out.append(line)
        return "\n".join(out)
    t = tampered(markdown=boiler)
    rep = audit_of(case, index, table, t[0])
    expect("tamper: boilerplate limitation caught",
           any(r["name"] == "LIMITS_CONCRETE" and not r["ok"] for r in rep["rows"]))

    def bad_claim(dr):
        if dr["claims"]:
            dr["claims"][0]["locator"] = "train.yaml@999-999"
        return dr
    t = tampered(markdown=lambda m: m)
    t[0]["claims"] and t[0]["claims"].__setitem__(0, {**t[0]["claims"][0],
                                                      "locator": "train.yaml@999-999"})
    rep = audit_of(case, index, table, t[0])
    expect("tamper: corrupt claim locator caught",
           any(r["name"] == "CLAIM_LOCATORS_RESOLVE" and not r["ok"] for r in rep["rows"]))

    t = tampered(table=lambda tab: tab["rows"][0].__setitem__(
        "locator", "train.yaml@999-999"))
    rep = audit_of(case, index, t[2], t[0])
    expect("tamper: corrupt param locator caught",
           any(r["name"] == "PARAM_LOCATORS_RESOLVE" and not r["ok"] for r in rep["rows"]))

    def unquote(m):
        return m.replace("   - 输出：`test em=0.542 f1=0.726`",
                         "   - 输出：test em=0.542 f1=0.726", 1)
    t = tampered(markdown=unquote)
    rep = audit_of(case, index, table, t[0])
    expect("tamper: unquoted test score caught",
           any(r["name"] == "NUMBERS_TRACED" and not r["ok"] for r in rep["rows"]))

    def conflict_in_prose(m):
        return m.replace("## 3.7 需人工确认",
                         "## 3.7 需人工确认\n\n本方法最终采用学习率 0.0001。", 1)
    t = tampered(markdown=conflict_in_prose)
    rep = audit_of(case, index, table, t[0])
    expect("tamper: conflict value as prose caught",
           any(r["name"] == "NO_BLOCKED_VALUES_IN_PROSE" and not r["ok"]
               for r in rep["rows"]))

    t = tampered(markdown=lambda m: m.replace("## 3.7 需人工确认", "## 3.7 备注", 1))
    rep = audit_of(case, index, table, t[0])
    expect("tamper: hidden confirmation block caught",
           any(r["name"] == "GAPS_EXPLICIT" and not r["ok"] for r in rep["rows"]))

    def drop_section(m):
        return m.replace("## 3.4 数据集与划分", "## 3.4 其他说明", 1)
    t = tampered(markdown=drop_section)
    rep = audit_of(case, index, table, t[0])
    expect("tamper: renamed dataset section caught",
           any(r["name"] == "DATASET_SPEC" and not r["ok"] for r in rep["rows"]))

    t = tampered(index=lambda idx: idx.__setitem__("datasets", []))
    rep = audit_of(case, t[1], table, draft_result)
    expect("tamper: dataset card emptied caught",
           any(r["name"] == "DATASET_SPEC" and not r["ok"] for r in rep["rows"]))

    t = tampered(markdown=lambda m: m.replace("## 3.2 实验设置\n", "", 1))
    rep = audit_of(case, index, table, t[0])
    expect("tamper: dropped setup heading caught",
           any(r["name"] == "MARKDOWN_SHAPE" and not r["ok"] for r in rep["rows"]))

    t = tampered(markdown=lambda m: m.replace("### 训练与评测条件\n", "", 1))
    rep = audit_of(case, index, table, t[0])
    expect("tamper: merged setup subsection caught",
           any(r["name"] == "SETUP_SEPARATED" and not r["ok"] for r in rep["rows"]))

    def drop_one_control(m):
        lines = m.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("- `") and "基线" in line:
                del lines[i]
                break
        return "\n".join(lines)
    t = tampered(markdown=drop_one_control)
    rep = audit_of(case, index, table, t[0])
    expect("tamper: dropped control statement caught",
           any(r["name"] == "BASELINE_VERSIONED" and not r["ok"] for r in rep["rows"]))

    def value_unquoted(dr):
        # a sourced value rewritten so it no longer matches the material
        for claim in dr["claims"]:
            if claim["value"] == "0.7":
                claim["value"] = "0.8"
                break
        return dr
    t = tampered(markdown=lambda m: m)
    value_unquoted(t[0])
    rep = audit_of(case, index, table, t[0])
    expect("tamper: drift claim value caught",
           any(r["name"] == "CLAIMS_QUOTE_MATERIAL" and not r["ok"] for r in rep["rows"]))

    def strip_step_fields(dr):
        return dr
    t = tampered(index=lambda idx: idx["steps"][0]["fields"].clear()
                 if idx["steps"] else None)
    rep = audit_of(case, t[1], table, draft_result)
    expect("tamper: field-less step caught",
           any(r["name"] == "STEPS_ORDERED" and not r["ok"] for r in rep["rows"]))

    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    case, index, table, draft_result = fresh_run(args.input)
    results = checks(case, index, table, draft_result)
    passed = sum(1 for _, ok, _ in results if ok)
    print("\n%d/%d checks passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
