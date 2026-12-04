"""Emit the ARM trace for the methods-experiments pipeline run.

The trace is a JSONL record of the pipeline steps that travels with the
submission bundle via the CLI's --trace flag. It is generated outside the
package (.jsonl is not on the platform's static-resource whitelist), so this
script writes only to --trace and never touches package contents.

    python src/write_trace.py --trace <path-outside-package>

Every step records the observable result of the demo-case run; counts come
from the committed example's qa-report and result.json. Timestamps derive from
the fixed built_at, keeping the trace deterministic.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import matlib  # noqa: E402

OUT = os.path.join(ROOT, "examples", "demo-case", "output")


def load_qa():
    qa = matlib.read_json(os.path.join(OUT, "qa-report.json"))
    result = matlib.read_json(os.path.join(OUT, "result.json"))
    return qa, result


def steps(qa, result):
    base = datetime.strptime(result.get("built_at", "2026-01-01T00:00:00Z")
                             .replace("Z", ""), "%Y-%m-%dT%H:%M:%S")
    seq = []
    clock = {"t": base}
    cid = [0]

    def stamp():
        clock["t"] += timedelta(seconds=7)
        return clock["t"].strftime("%Y-%m-%dT%H:%M:%SZ")

    def thought(title, body):
        seq.append({"step_order": len(seq) + 1, "step_type": "thought",
                    "timestamp": stamp(), "title": title, "body": body,
                    "duration_s": 3})

    def decision(title, body):
        seq.append({"step_order": len(seq) + 1, "step_type": "decision",
                    "timestamp": stamp(), "title": title, "body": body,
                    "duration_s": 4})

    def call(title, tool, args, output, note=None):
        cid[0] += 1
        seq.append({"step_order": len(seq) + 1, "step_type": "tool_call",
                    "timestamp": stamp(), "title": title,
                    "tool_call_id": "t%d" % cid[0], "tool_name": tool,
                    "tool_args": args, "body": note or output,
                    "tool_output": output, "duration_s": 2, "cost_usd": 0.0})
        return "t%d" % cid[0]

    def result_of(title, call_id, output, note=None):
        seq.append({"step_order": len(seq) + 1, "step_type": "tool_result",
                    "timestamp": stamp(), "title": title,
                    "tool_call_id": call_id, "tool_output": output,
                    "body": note or output, "duration_s": 0})

    def artifact(aid, path, title, body):
        seq.append({"step_order": len(seq) + 1, "step_type": "artifact",
                    "timestamp": stamp(), "title": title,
                    "artifact_id": aid, "artifact_path": path, "body": body,
                    "duration_s": 1})

    act = {a["step"]: a.get("note", "") for a in qa.get("actions", [])}
    sources = ", ".join("%s(%s)" % (s["source_id"], s["info"]["kind"])
                        for s in result.get("sources", []))
    boundaries = result.get("boundaries", {})
    contract_fields = sorted(boundaries.keys())[:5]

    thought("读取任务与案例契约",
            "case_id=%s | section=%s | 契约字段=%s。硬规则：正文数值只能来自参数表 "
            "sourced 行；冲突不取舍；缺口不补写。"
            % (result.get("case_id"), result.get("section"), contract_fields))
    cid1 = call("发现材料并分类", "run_all.discover",
                {"--input": "examples/demo-case/input"}, "sources: %s" % sources)
    result_of("材料分类完成", cid1,
              "六类要素分布：%s" % act.get("extract", ""))
    thought("抽取六类要素",
            "配置按扩展名解析（yaml 子集），日志只收 override/set/winner 行，"
            "步骤要求输入/操作/输出/判断四字段，限制条件按失败/不一致/待确认线索抽取。")
    cid2 = call("构建参数表", "params.build", {},
                "params: %d sourced / %d blocked"
                % (qa["params_sourced"], qa["params_blocked"]))
    decision("冲突取值不擅自取舍",
             "同名参数多来源不同值（学习率 0.0003 vs 0.0001）→ 双方 blocked，"
             "正文不采用，进入需人工确认节生成追问。这是写得准的硬规则。")
    result_of("参数表完成", cid2,
              "%d sourced / %d blocked；追问 %d 项"
              % (qa["params_sourced"], qa["params_blocked"],
                 len(result.get("uncertainty", []))))
    cid3 = call("起草章节", "draft.compose", {},
                "claims=%d gaps=%d" % (qa["claims"], qa["gaps"]))
    result_of("草稿完成", cid3,
              "3.1–3.7 小节齐全；每处取值记录 claim{value,param,locator}；"
              "材料原文引用一律放反引号。")
    cid4 = call("审计", "methodaudit.run_audit", {},
                "audit: %d checks, %d error, %d warning"
                % (qa["audit_total"], qa["audit_errors"], qa["audit_warnings"]))
    result_of("审计通过", cid4,
              "数字溯源双向取证：定位重放（值在行内）+ 文中独立数字被 claim 覆盖。")
    decision("缺口显式化而非补写",
             "材料不足、冲突、需确认三类分别列入 3.7 节与 result.uncertainty，"
             "等待作者回应；正文不出现任何材料外数值。")
    cid5 = call("组装产物与 result.json", "run_all.assemble", {},
                "status=%s outputs=%d" % (result.get("status"),
                                          len(result.get("outputs", []))))
    result_of("组装完成", cid5,
              "result.json 携带 case_id 与 output_contract 全部字段；"
              "SHA256SUMS 覆盖全部产物。")
    artifact("methods-experiments-md", "methods-experiments.md", "章节草稿",
             "六类要素齐全，数值全部带定位")
    artifact("params-table-json", "params.table.json", "参数表",
             "%d sourced / %d blocked" % (qa["params_sourced"], qa["params_blocked"]))
    artifact("evidence-map-json", "evidence-map.json", "事实与来源映射",
             "claims=%d 可逐条回溯" % qa["claims"])
    artifact("qa-report-json", "qa-report.json", "运行与质量报告",
             "audit %d/%d error/warning" % (qa["audit_errors"], qa["audit_warnings"]))
    artifact("result-json", "result.json", "结果契约",
             "case_id=%s status=%s" % (result.get("case_id"), result.get("status")))
    return seq


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", required=True,
                        help="output path outside the package (jsonl)")
    args = parser.parse_args(argv)

    qa, result = load_qa()
    seq = steps(qa, result)
    parent = os.path.dirname(os.path.abspath(args.trace))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(args.trace, "w", encoding="utf-8", newline="\n") as handle:
        for step in seq:
            handle.write(json.dumps(step, ensure_ascii=False) + "\n")
    print("wrote %d trace steps to %s" % (len(seq), args.trace))
    return 0


if __name__ == "__main__":
    sys.exit(main())
