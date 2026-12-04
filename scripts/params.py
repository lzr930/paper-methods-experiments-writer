"""Parameter table: every value carries unit, target and a resolvable source.

The table is the single channel through which a value may enter the manuscript.
Rows whose status is not `sourced` (conflict / needs_confirmation) are rendered
into the human-confirmation block instead — they are never silently turned into
prose. `build` also produces the value index the draft and audit share, so every
numeric literal in the section can be traced back to a material locator.
"""

import re

import extract as ex_mod


def normalise_value(value):
    return re.sub(r"\s+", " ", str(value)).strip()


def build(index, case):
    """Assemble the parameter table rows from the extraction index.

    Conflict rows keep their status; the author must resolve them, so they are
    exported in `needs_confirmation` rather than given a chosen value.
    """
    rows = []
    for row in index["params"]:
        entry = {
            "name": row["name"],
            "short": row["short"],
            "value": row["value"],
            "unit": row["unit"],
            "target": row["target"],
            "source_kind": row["source_kind"],
            "locator": row["locator"],
            "status": row["status"],
        }
        if row.get("note"):
            entry["note"] = row["note"]
        if row.get("conflict_with"):
            entry["conflict_with"] = row["conflict_with"]
        rows.append(entry)
    rows.sort(key=lambda r: (r["target"], r["name"], r["locator"]))

    sourced = [r for r in rows if r["status"] == "sourced"]
    blocked = [r for r in rows if r["status"] != "sourced"]

    value_index = {}
    for row in sourced:
        value_index.setdefault(normalise_value(row["value"]), []).append(row["name"])

    confirmation = []
    for conflict in index["conflicts"]:
        confirmation.append({
            "kind": "conflict",
            "param": conflict["param"],
            "detail": "材料给出多个取值：%s" % ", ".join(
                "%s (%s)" % (v, l) for v, l in zip(conflict["values"], conflict["rows"])),
            "question": "%s 应以哪个来源为准？请作者确认后替换正文。" % conflict["param"],
            "locators": conflict["rows"],
        })
    return {
        "rows": rows,
        "sourced": sourced,
        "blocked": blocked,
        "value_index": value_index,
        "needs_confirmation": confirmation,
    }


def row_by_name(table, dotted):
    for row in table["rows"]:
        if row["name"] == dotted:
            return row
    return None


def first_value(table, dotted, default=None):
    row = row_by_name(table, dotted)
    if row and row["status"] == "sourced":
        return normalise_value(row["value"])
    return default


def markdown(table, title="参数配置表"):
    """Render the sourced rows as a markdown table with provenance columns."""
    lines = ["## %s" % title, "",
             "| 参数 | 取值 | 单位 | 作用对象 | 来源 | 定位 |",
             "|---|---|---|---|---|---|"]
    for row in table["sourced"]:
        lines.append("| `%s` | %s | %s | %s | %s | `%s` |" % (
            row["name"], normalise_value(row["value"]), row["unit"] or "—",
            row["target"], row["source_kind"], row["locator"]))
    lines.append("")
    if table["blocked"]:
        lines.append("未采用的取值（冲突或无来源，需作者确认，见「需人工确认」节）：")
        for row in table["blocked"]:
            lines.append("- `%s` = `%s`（%s，`%s`）" % (
                row["name"], normalise_value(row["value"]), row["status"], row["locator"]))
        lines.append("")
    lines.append("规则：正文只允许出现本表 `sourced` 行的取值；表外数值视为编造，"
                 "由 `methodaudit` 的 NUMBERS_TRACED 检查兜底。")
    return "\n".join(lines)


def json_view(table):
    return {
        "rows": table["rows"],
        "sourced_count": len(table["sourced"]),
        "blocked_count": len(table["blocked"]),
        "needs_confirmation": table["needs_confirmation"],
    }
