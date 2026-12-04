"""Compose the Methods & Experiments section from the element index.

Hard rule: a value may enter the prose only through the parameter table. Every
fragment that carries a value is recorded as a claim {value, param, locator};
the numeric-literal audit later proves no value appears without such a claim.
Material gaps are written down as explicit gap notes — the draft never fills a
missing condition with a plausible number.
"""

import re

import matlib
import params as params_mod

SIX_CLASSES = ["steps", "setup", "params", "datasets", "controls", "repro"]


def _norm(value):
    return re.sub(r"\s+", " ", str(value)).strip()


class Composer:
    def __init__(self, index, table, case):
        self.index = index
        self.table = table
        self.case = case
        self.claims = []
        self.gaps = []

    # -- claim helper ---------------------------------------------------

    def claim(self, section, text, value, param, locator, derived=False):
        self.claims.append({
            "id": "claim-%03d" % (len(self.claims) + 1),
            "section": section,
            "text": text,
            "value": _norm(value),
            "param": param,
            "locator": locator,
            "derived": derived,
        })

    def gap(self, klass, detail, question):
        self.gaps.append({"class": klass, "detail": detail, "question": question})

    # -- value helpers ---------------------------------------------------

    def val(self, dotted, default=None):
        return params_mod.first_value(self.table, dotted, default)

    def rows_with_prefix(self, prefix):
        return [r for r in self.table["sourced"] if r["name"].startswith(prefix)]

    # -- sections ---------------------------------------------------------

    def sec_steps(self):
        lines = ["## 3.1 方法步骤", ""]
        steps = self.index["steps"]
        if not steps:
            self.gap("steps", "材料未提供可排序的步骤记录",
                     "请提供实验记录中的有序步骤（每步输入/操作/输出/判断）。")
            lines.append("> 材料缺口：未提供有序步骤记录，本节留空待补，不编排。")
            lines.append("")
            return lines, "missing"
        lines.append("按实验记录还原的操作序列（每步含输入、操作、输出与判断条件）：")
        lines.append("")
        for step in steps:
            lines.append("%d. %s（`%s`）" % (step["n"], step["action"], step["locator"]))
            for key in ("输入", "操作", "输出", "判断", "命令", "工具"):
                if key in step["fields"]:
                    text = step["fields"][key]
                    if key == "命令":
                        lines.append("   - %s：`%s`（来源 `%s`）" % (key, text, step["locator"]))
                    else:
                        lines.append("   - %s：`%s`" % (key, text))
        lines.append("")
        return lines, "written"

    def sec_setup(self):
        lines = ["## 3.2 实验设置", ""]
        setup_items = self.index["setup"]
        if not setup_items:
            self.gap("setup", "材料未提供环境说明", "请提供硬件、软件版本与运行环境清单。")
            lines.append("> 材料缺口：未提供环境与运行条件说明。")
            lines.append("")
            return lines, "missing"
        lines.append("### 环境与软件版本")
        lines.append("")
        for item in setup_items:
            lines.append("- %s（`%s`）" % (item["text"], item["locator"]))
        # claims come from env.* param rows so every literal here is traceable
        for row in self.rows_with_prefix("env."):
            self.claim("3.2 环境与软件版本", row["name"], row["value"],
                       row["name"], row["locator"])
        lines.append("")
        lines.append("### 训练与评测条件")
        lines.append("")
        train_hw = self.val("env.gpu") or self.val("env.device")
        eval_hw = self.val("eval.eval_gpu") or self.val("env.eval_gpu")
        if train_hw:
            lines.append("- 训练硬件：%s（%s）" % (train_hw, "env.gpu"))
        if eval_hw:
            lines.append("- 评测硬件：%s（协议文件，`%s`）" % (
                eval_hw, self._row_locator("eval.eval_gpu")))
        if train_hw and eval_hw and train_hw != eval_hw:
            lines.append("- 训练与评测硬件不同，本节分开陈述，不合并成一句。")
        for row in self.rows_with_prefix("log.") + self.rows_with_prefix("eval."):
            self.claim("3.2 训练与评测条件", row["name"], row["value"],
                       row["name"], row["locator"])
        lines.append("")
        return lines, "written"

    def _row_locator(self, dotted):
        for row in self.table["rows"]:
            if row["name"] == dotted:
                return row["locator"]
        return "unknown@1-1"

    def sec_params(self):
        lines = ["## 3.3 参数配置", ""]
        if not self.table["sourced"]:
            self.gap("params", "材料未提供可解析的参数", "请提供配置文件或协议文件。")
        lines.append(params_mod.markdown(self.table))
        for row in self.table["sourced"]:
            self.claim("3.3 参数配置（表）", row["name"], row["value"],
                       row["name"], row["locator"])
        lines.append("")
        return lines, "written"

    def sec_datasets(self):
        lines = ["## 3.4 数据集与划分", ""]
        cards = self.index["datasets"]
        if not cards:
            self.gap("datasets", "材料未提供数据集说明",
                     "请提供数据集名称、版本、规模、划分与预处理说明。")
            lines.append("> 材料缺口：未提供数据集卡片。")
            lines.append("")
            return lines, "missing"
        for card in cards:
            lines.append("### %s" % card["name_hint"])
            lines.append("")
            fields = card["fields"]
            wanted = ["名称", "版本", "规模", "划分", "预处理", "下载", "许可",
                      "name", "version", "size", "split", "preprocess", "download", "license"]
            for key, item in fields.items():
                label = key
                if key not in wanted and not any(w in key.lower() for w in
                                                 ("name", "version", "size", "split",
                                                  "pre", "download", "license", "划分")):
                    continue
                lines.append("- %s：%s（`%s`）" % (label, item["value"], item["locator"]))
                dotted = "dataset." + re.sub(r"\s+", "_", key.lower())
                self.claim("3.4 数据集与划分", dotted, item["value"],
                           dotted, item["locator"])
            lines.append("")
        return lines, "written"

    def sec_controls(self):
        lines = ["## 3.5 对照实验", ""]
        controls = self.index["controls"]
        if not controls:
            self.gap("controls", "材料未提供基线或对照说明",
                     "请提供基线名称、版本与对照条件（同预算/同硬件/同数据）。")
            lines.append("> 材料缺口：未提供对照实验说明。")
            lines.append("")
            return lines, "missing"
        lines.append("材料中与基线/对照相关的原始陈述（逐条带定位，比较条件不并句）：")
        lines.append("")
        for item in controls:
            lines.append("- `%s`（%s，`%s`）" % (item["text"], item["source_id"], item["locator"]))
        baseline = self.val("eval.baseline")
        if baseline:
            lines.append("")
            lines.append("本方法对照的基线为 %s；比较条件以材料原句为准，凡条件缺失处"
                         "在「需人工确认」节列出，不补写。" % baseline)
            self.claim("3.5 对照实验", "eval.baseline", baseline,
                       "eval.baseline",
                       (self.table["rows"] and
                        [r for r in self.table["rows"] if r["name"] == "eval.baseline"][0]["locator"]))
        lines.append("")
        return lines, "written"

    def sec_repro_limits(self):
        lines = ["## 3.6 可复现性与限制条件", ""]
        repro = self.index["repro"]
        lines.append("### 复现清单")
        lines.append("")
        checklist = []
        code_version = repro["versions"]
        if code_version:
            for item in code_version:
                checklist.append(("代码版本", item["text"], item["locator"]))
        env_rows = self.rows_with_prefix("env.")
        if env_rows:
            loc = env_rows[0]["locator"]
            sid = loc.split("@")[0]
            checklist.append(("环境", "软件与硬件清单见 %s（共 %s 行环境记录）"
                              % (sid, self._span(sid)), loc))
        if repro["commands"]:
            for item in repro["commands"]:
                checklist.append(("命令", item["text"], item["locator"]))
        if repro["seeds"]:
            uniq = sorted({s["value"] for s in repro["seeds"]})
            locs = ", ".join(s["locator"] for s in repro["seeds"][:3])
            checklist.append(("随机种子", ", ".join(uniq), locs))
        if self.index["datasets"]:
            card = self.index["datasets"][0]
            dl = card["fields"].get("下载") or card["fields"].get("download")
            if dl:
                checklist.append(("数据获取", dl["value"], dl["locator"]))
        if repro["repeats"]:
            for item in repro["repeats"]:
                checklist.append(("重复次数", item["text"], item["locator"]))
        if not checklist:
            self.gap("repro", "材料不足以给出复现清单",
                     "请提供代码版本、环境、命令、数据获取方式、种子与重复次数。")
            lines.append("> 材料缺口：复现要素不齐，无法给出清单。")
        else:
            for i, (label, text, loc) in enumerate(checklist, 1):
                lines.append("%d. **%s**：`%s`（`%s`）" % (i, label, text, loc))
        lines.append("")
        lines.append("### 限制条件")
        lines.append("")
        limits = self.index["limits"]
        if not limits:
            lines.append("> 材料中未发现显式局限记录；此处不套用模板限制语句。")
        for item in limits[:8]:
            lines.append("- 材料 `%s` 记录：`%s`（`%s`）" % (
                item["source_id"], item["text"], item["locator"]))
        lines.append("")
        for item in limits[:8]:
            self.claim("3.6 限制条件（引文）", "limits.quote", item["text"],
                       "limits.quote", item["locator"])
        return lines, "written"

    def _span(self, sid):
        lines = self.index["lines"].get(sid) or []
        return str(len(lines))

    def sec_confirmation(self):
        lines = ["## 3.7 需人工确认", ""]
        items = list(self.table["needs_confirmation"])
        for gap in self.gaps:
            items.append({
                "kind": "material_gap",
                "param": gap["class"],
                "detail": gap["detail"],
                "question": gap["question"],
                "locators": [],
            })
        if not items:
            lines.append("本案例材料齐全，无待确认项。")
            lines.append("")
            return lines, "written"
        for item in items:
            locs = ", ".join("`%s`" % l for l in item.get("locators", [])) or "—"
            lines.append("- **[%s]** `%s`：`%s` 追问：%s（%s）" % (
                item["kind"], item.get("param", ""), item.get("detail", ""),
                item.get("question", ""), locs))
        lines.append("")
        return lines, "written"

    # -- compose ------------------------------------------------------------

    def compose(self):
        parts = ["# 方法与实验", ""]
        intro = (self.case.get("brief") or
                 "本节由实验材料（配置、日志、数据说明与实验记录）逐条还原；"
                 "每个数值可经参数表回溯到来源定位。")
        parts.append(intro)
        parts.append("")
        coverage = {}
        builders = [self.sec_steps, self.sec_setup, self.sec_params,
                    self.sec_datasets, self.sec_controls, self.sec_repro_limits]
        for builder in builders:
            lines, state = builder()
            parts.extend(lines)
            name = builder.__name__.replace("sec_", "")
            coverage[name] = state
        conf_lines, _ = self.sec_confirmation()
        parts.extend(conf_lines)
        return {
            "markdown": "\n".join(parts).rstrip() + "\n",
            "claims": self.claims,
            "coverage": coverage,
            "gaps": self.gaps,
        }


def compose(index, table, case):
    return Composer(index, table, case).compose()
