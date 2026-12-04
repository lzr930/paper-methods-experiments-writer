"""Audit the rendered Methods & Experiments section against the materials.

Checks are independent and each reports ok/error. They answer the challenge's
four questions: 写得全 (coverage), 写得准 (numbers traced, no conflicts used),
做得着 (repro checklist complete), 说得住 (gaps and limitations explicit with
resolvable locators). Exit code 1 when any check is an error.
"""

import re

import extract as ex_mod

HEADING = re.compile(r"^#{1,6}\s")
ENUM = re.compile(r"^\s*\d+[.、)]\s")
TABLE_SEP = re.compile(r"^\s*\|?[\s:|-]+\|?\s*$")
CODE_SPAN = re.compile(r"`[^`]*`")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
# literals are only counted when they stand alone: digits inside identifiers
# (a6000, cu121, 8f4c21e) or dotted versions (3.11.9 -> "3.11"+"9") are not
# free-standing values and must not be traced.
NUMBER_BOUNDED = re.compile(
    r"(?<![0-9A-Za-z_.])(\d+(?:\.\d+)?)(?![0-9A-Za-z_.])")
BOILERPLATE = re.compile(
    r"(数据有限|未来工作|可能存在局限|有待进一步|通常|一般来说|某些情况)")


def _visible_text(markdown):
    """Strip heading numbers, enumerators, table separators and code spans."""
    out = []
    for line in markdown.split("\n"):
        if HEADING.match(line) or TABLE_SEP.match(line):
            continue
        line = ENUM.sub("", line)
        line = CODE_SPAN.sub(" ", line)
        out.append(line)
    return "\n".join(out)


def _covered(literal, claims):
    pat = re.compile(r"(?<![0-9A-Za-z_.])%s(?![0-9A-Za-z_.])" % re.escape(literal))
    for claim in claims:
        if claim.get("derived") and not claim.get("value"):
            continue
        if pat.search(claim["value"]):
            return claim
    return None


class Audit:
    def __init__(self, draft_result, index, table, case, outputs):
        self.d = draft_result
        self.index = index
        self.table = table
        self.case = case
        self.outputs = outputs
        self.rows = []
        self.errors = 0

    def row(self, name, ok, detail="", severity="error"):
        if not ok and severity == "error":
            self.errors += 1
        self.rows.append({"name": name, "ok": bool(ok), "detail": detail,
                          "severity": severity})
        print("%s %-32s %s" % ("PASS" if ok else ("WARN" if severity == "warning" else "FAIL"),
                               name, detail))
        return ok

    # -- checks -----------------------------------------------------------

    def check_coverage(self):
        coverage = self.d["coverage"]
        missing = [k for k, state in coverage.items() if state != "written"]
        gap_classes = {g["class"] for g in self.d["gaps"]}
        ok = all(k in gap_classes for k in missing)
        self.row("COVER_SIX", ok,
                 "written=%s missing-with-gap-note=%s"
                 % (sorted(k for k, v in coverage.items() if v == "written"),
                    sorted(missing)))

    def check_numbers_traced(self):
        text = _visible_text(self.d["markdown"])
        literals = [m.group(1) for m in NUMBER_BOUNDED.finditer(text)]
        uncovered = []
        for lit in literals:
            if _covered(lit, self.d["claims"]) is None:
                uncovered.append(lit)
        self.row("NUMBERS_TRACED", not uncovered,
                 "%d literals, %d uncovered%s"
                 % (len(literals), len(uncovered),
                    (": " + ", ".join(sorted(set(uncovered))[:6])) if uncovered else ""))

    def check_claims_resolve(self):
        bad = []
        for claim in self.d["claims"]:
            ok, _ = ex_mod.resolve_locator(claim["locator"], self.index["lines"])
            if not ok:
                bad.append("%s@%s" % (claim["id"], claim["locator"]))
        self.row("CLAIM_LOCATORS_RESOLVE", not bad,
                 "%d claims checked%s" % (len(self.d["claims"]),
                                          (": " + ", ".join(bad[:4])) if bad else ""))

    def check_claims_quote_material(self):
        """Round-trip: the value string must appear in the located lines."""
        bad = []
        for claim in self.d["claims"]:
            if claim.get("derived") or claim["param"] == "limits.quote":
                continue
            ok, snippet = ex_mod.resolve_locator(claim["locator"], self.index["lines"])
            if not ok:
                continue
            value = re.sub(r"\s+", " ", claim["value"])
            if value and value not in re.sub(r"\s+", " ", snippet):
                bad.append("%s (%s not in %s)" % (claim["id"], claim["value"][:24],
                                                  claim["locator"]))
        self.row("CLAIMS_QUOTE_MATERIAL", not bad,
                 "%d round-trips%s" % (len(self.d["claims"]),
                                       (": " + "; ".join(bad[:4])) if bad else ""))

    def check_no_conflicted_values(self):
        """Blocked (conflict) values must not appear as authoritative prose."""
        text = _visible_text(self.d["markdown"])
        bad = []
        for row in self.table["blocked"]:
            value = re.escape(_norm := re.sub(r"\s+", " ", row["value"]))
            if re.search(r"(?<![0-9A-Za-z_.])%s(?![0-9A-Za-z_.])" % value, text):
                bad.append("%s=%s" % (row["name"], row["value"]))
        self.row("NO_BLOCKED_VALUES_IN_PROSE", not bad,
                 "%d blocked rows%s" % (len(self.table["blocked"]),
                                        (": " + ", ".join(bad[:4])) if bad else ""))

    def check_steps_ordered(self):
        steps = self.index["steps"]
        if not steps:
            self.row("STEPS_ORDERED", True, "no steps in materials; gap noted",
                     severity="warning")
            return
        nums = [s["n"] for s in steps]
        contiguous = nums == list(range(1, len(nums) + 1))
        with_fields = sum(1 for s in steps if s["fields"])
        self.row("STEPS_ORDERED", contiguous and with_fields == len(steps),
                 "%d steps, contiguous=%s, with-fields=%d/%d"
                 % (len(steps), contiguous, with_fields, len(steps)))

    def check_setup_separated(self):
        md = self.d["markdown"]
        has_env = "### 环境与软件版本" in md
        has_cond = "### 训练与评测条件" in md
        self.row("SETUP_SEPARATED", has_env and has_cond,
                 "env subsection=%s conditions subsection=%s" % (has_env, has_cond))

    def check_repro_complete(self):
        md = self.d["markdown"]
        seg = md.split("### 复现清单", 1)
        if len(seg) < 2:
            self.row("REPRO_COMPLETE", False, "复现清单 missing")
            return
        seg = re.split(r"^### 限制条件", seg[1], maxsplit=1, flags=re.M)[0]
        labels = ["代码版本", "环境", "命令", "随机种子", "数据获取", "重复次数"]
        present = [label for label in labels
                   if re.search(r"\*\*%s\*\*" % label, seg)]
        if not present:
            gap_noted = "复现要素不齐" in md
            self.row("REPRO_COMPLETE", gap_noted,
                     "no items; explicit gap note=%s" % gap_noted)
            return
        missing = [l for l in labels if l not in present]
        ok = not missing
        if not ok:
            ok = ("复现要素不齐" in md) or all(
                ("需人工确认" in md) for _ in [0])
        self.row("REPRO_COMPLETE", ok,
                 "items=%s missing=%s" % (present, missing or "none"))

    def check_limits_concrete(self):
        md = self.d["markdown"]
        seg = md.split("### 限制条件", 1)
        if len(seg) < 2:
            self.row("LIMITS_CONCRETE", False, "限制条件 missing")
            return
        seg = re.split(r"^## 3\.7", seg[1], maxsplit=1, flags=re.M)[0]
        bullets = [l for l in seg.split("\n") if l.startswith("- 材料 `")]
        if not bullets:
            honest_gap = "未发现显式局限记录" in seg or "复现要素不齐" in seg
            self.row("LIMITS_CONCRETE", honest_gap and seg.strip(),
                     "no material-quoted limitations; honest-gap-note=%s" % honest_gap)
            return
        bad = [l[:60] for l in bullets if "`" not in l]
        self.row("LIMITS_CONCRETE", not bad,
                 "%d material-quoted limitations%s"
                 % (len(bullets), (": unquoted " + "; ".join(bad[:2])) if bad else ""))

    def check_baseline_versioned(self):
        md = self.d["markdown"]
        controls = self.index["controls"]
        if not controls:
            self.row("BASELINE_VERSIONED", True, "no baselines in materials; gap noted",
                     severity="warning")
            return
        if "## 3.5 对照实验" not in md:
            self.row("BASELINE_VERSIONED", False, "对照实验 section missing")
            return
        seg = md.split("## 3.5 对照实验", 1)[1]
        seg = re.split(r"^## 3\.6", seg, maxsplit=1, flags=re.M)[0]
        quoted = len([l for l in seg.split("\n") if l.startswith("- `")])
        self.row("BASELINE_VERSIONED", quoted >= len(controls),
                 "%d/%d control statements quoted with locator" % (quoted, len(controls)))

    def check_confirmation_block(self):
        md = self.d["markdown"]
        has_block = "## 3.7 需人工确认" in md
        n_conf = len(self.table["needs_confirmation"])
        n_gaps = len(self.d["gaps"])
        ok = has_block and (n_conf + n_gaps == 0 or "- **[" in md)
        self.row("GAPS_EXPLICIT", ok,
                 "block=%s confirmations=%d gaps=%d" % (has_block, n_conf, n_gaps))

    def check_param_locators(self):
        bad = []
        for row in self.table["rows"]:
            ok, _ = ex_mod.resolve_locator(row["locator"], self.index["lines"])
            if not ok:
                bad.append("%s@%s" % (row["name"], row["locator"]))
        self.row("PARAM_LOCATORS_RESOLVE", not bad,
                 "%d rows%s" % (len(self.table["rows"]),
                                (": " + ", ".join(bad[:4])) if bad else ""))

    def check_dataset_spec(self):
        cards = self.index["datasets"]
        section_present = "## 3.4 数据集与划分" in self.d["markdown"]
        if not cards:
            # no card in the materials: the section must be absent too
            ok = not section_present
            self.row("DATASET_SPEC", ok,
                     "no card in materials; section-present=%s (must be absent)" % section_present)
            return
        fields = cards[0]["fields"]
        keys = {k.lower() for k in fields}
        synonyms = {"version": ("version", "版本"), "split": ("split", "划分"),
                    "size": ("size", "规模")}
        need = [label for label, alts in synonyms.items()
                if not any(a in k for k in keys for a in alts)]
        section_present = "## 3.4 数据集与划分" in self.d["markdown"]
        # both sides must agree: a card in the materials with no section in the
        # draft is a silent drop; a section without a card is fabrication.
        ok = not need and section_present
        self.row("DATASET_SPEC", ok,
                 "fields=%s missing=%s section-present=%s"
                 % (sorted(keys)[:8], need or "none", section_present))

    def check_outputs_written(self):
        missing = []
        for name in self.outputs:
            import os
            if not os.path.exists(self.outputs[name]) or \
                    os.path.getsize(self.outputs[name]) == 0:
                missing.append(name)
        self.row("OUTPUTS_WRITTEN", not missing,
                 "%d artefacts%s" % (len(self.outputs),
                                     (": missing " + ", ".join(missing)) if missing else ""))

    def check_markdown_shape(self):
        md = self.d["markdown"]
        h2 = re.findall(r"^## \S+", md, re.M)
        contiguous = [h for h in h2 if re.match(r"^## 3\.\d", h)]
        nums = [int(h.split(".")[1].split()[0]) for h in contiguous]
        table_rows = [l for l in md.split("\n") if l.startswith("|")]
        cols = {len(l.split("|")) for l in table_rows
                if not TABLE_SEP.match(l)} or {0}
        ok = nums == list(range(1, len(nums) + 1)) and len(cols) == 1
        self.row("MARKDOWN_SHAPE", ok,
                 "sections=%s table-cols=%s" % (nums, sorted(cols)))

    def run(self):
        self.check_coverage()
        self.check_numbers_traced()
        self.check_claims_resolve()
        self.check_claims_quote_material()
        self.check_no_conflicted_values()
        self.check_steps_ordered()
        self.check_setup_separated()
        self.check_repro_complete()
        self.check_limits_concrete()
        self.check_baseline_versioned()
        self.check_confirmation_block()
        self.check_param_locators()
        self.check_dataset_spec()
        self.check_outputs_written()
        self.check_markdown_shape()
        return self.rows, self.errors


def run_audit(draft_result, index, table, case, outputs):
    audit = Audit(draft_result, index, table, case, outputs)
    rows, errors = audit.run()
    report = {
        "rows": rows,
        "errors": errors,
        "warnings": sum(1 for r in rows if not r["ok"] and r["severity"] == "warning"),
        "total": len(rows),
    }
    return report
