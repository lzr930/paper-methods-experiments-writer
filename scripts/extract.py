"""Extract the six element classes from raw experimental materials.

Inputs are plain text: config files (yaml subset / json / key-value), run logs,
dataset cards and experiment records. Everything extracted carries a locator
`file@start-end` (1-based, inclusive) so the audit can reopen the material and
prove the value exists — nothing in this module may synthesise a value.

Element classes (the challenge's six):
  steps        ordered, executable procedure entries
  setup        hardware / software / environment conditions
  params       named values with unit, target and source
  datasets     name, version, size, splits, preprocessing
  controls     baselines with version and comparison conditions
  repro        seeds, repeats, code version, data acquisition, commands
plus `limits` cues (failed runs, mismatches, TODOs) that feed the limitations
subsection and the needs-confirmation list.
"""

import json
import os
import re

import matlib

# ----------------------------------------------------------------- locators


def read_material(path):
    """Return (text, lines) with original line boundaries preserved."""
    text = matlib.read_text(path)
    lines = text.split("\n")
    return text, lines


def locator(source_id, start, end):
    if end is None or end < start:
        end = start
    return "%s@%d-%d" % (source_id, start, end)


def resolve_locator(loc, materials):
    """materials: {source_id: lines}. Return (ok, joined_lines)."""
    head = loc.split("@", 1)
    if len(head) != 2:
        return False, ""
    sid, span = head
    m = re.match(r"^(\d+)-(\d+)$", span)
    if not m or sid not in materials:
        return False, ""
    a, b = int(m.group(1)), int(m.group(2))
    lines = materials[sid]
    if a < 1 or b < a or b > len(lines):
        return False, ""
    return True, "\n".join(lines[a - 1:b])


# ----------------------------------------------------------------- yaml subset


def _scalar(raw):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        return [part.strip().strip("'\"") for part in inner.split(",") if part.strip()]
    if raw.startswith(("'", '"')) and raw.endswith(("'", '"')) and len(raw) >= 2:
        return raw[1:-1]
    if re.match(r"^-?\d+$", raw):
        return int(raw)
    if re.match(r"^-?\d*\.\d+([eE][+-]?\d+)?$", raw):
        return float(raw)
    return raw


def parse_yaml_subset(text):
    """Parse the indentation-based key: value subset used by training configs.

    Returns a nested dict. Lines that are comments or unparsable are skipped;
    a material that needs more than this subset should be json instead.
    """
    root = {}
    stack = [(-1, root)]
    for raw_line in text.split("\n"):
        line = raw_line.rstrip()
        if not line.strip() or line.strip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        body = line.strip()
        if ":" not in body:
            continue
        key, _, value = body.partition(":")
        key = key.strip().strip("'\"")
        value = value.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if value == "":
            node = {}
            parent[key] = node
            stack.append((indent, node))
        else:
            parent[key] = _scalar(value)
    return root


# ----------------------------------------------------------------- json / kv


def parse_json_file(text):
    return json.loads(text)


KV_LINE = re.compile(r"^([^\s:=#][^:=]{0,60}?)\s*[:=]\s*(\S.*)$")


def parse_kv_lines(text):
    """key: value / key=value lines (env notes, small protocol files)."""
    rows = []
    for i, line in enumerate(text.split("\n"), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = KV_LINE.match(line)
        if m:
            rows.append((i, m.group(1).strip(), m.group(2).strip()))
    return rows


# ----------------------------------------------------------------- extraction


def _leaf_paths(tree, prefix=""):
    for key, value in tree.items():
        path = "%s.%s" % (prefix, key) if prefix else key
        if isinstance(value, dict):
            for item in _leaf_paths(value, path):
                yield item
        else:
            yield path, value


UNIT_HINTS = [
    (re.compile(r"(^|[^a-z])lr($|\.)|learning.?rate", re.I), ""),
    (re.compile(r"\bgb\b", re.I), "GB"),
    (re.compile(r"\bmb\b", re.I), "MB"),
    (re.compile(r"\bh\b|hours?\b|小时", re.I), "h"),
    (re.compile(r"\bmin(utes)?\b|分钟", re.I), "min"),
    (re.compile(r"tokens?\b", re.I), "tokens"),
    (re.compile(r"epochs?\b|轮", re.I), "epoch"),
    (re.compile(r"percent|ratio|比例", re.I), "ratio"),
]


def guess_unit(name, raw_line):
    for pattern, unit in UNIT_HINTS:
        if pattern.search(name) or (raw_line and pattern.search(raw_line)):
            return unit
    return ""


def short_name(dotted):
    return dotted.rsplit(".", 1)[-1].lower()


class Extractor:
    """Walk the material directory and pull out all six element classes."""

    def __init__(self, input_dir, found):
        self.input_dir = input_dir
        self.found = found
        self.lines = {}
        self.source_kind = {}
        for sid, path in found.items():
            if sid in ("case", "task"):
                continue
            _, lines = read_material(path)
            self.lines[sid] = lines
            self.source_kind[sid] = self._classify(sid, path, lines)

    # -- classification -------------------------------------------------

    @staticmethod
    def _classify(sid, path, lines):
        text = "\n".join(lines)
        ext = os.path.splitext(path)[1].lower()
        low = sid.lower()
        if ext in (".yaml", ".yml", ".json", ".toml") or low.startswith("config"):
            return "config"
        if low.startswith("env") or "environment" in low:
            return "environment"
        if low.startswith(("dataset", "data_card")):
            return "dataset_card"
        if low.startswith(("record", "notes", "protocol", "eval")):
            return "record"
        if low.startswith(("run", "log", "train_log")) or "run_id" in text[:400]:
            return "log"
        if "epoch" in text or "run_id" in text:
            return "log"
        return "record"

    # -- params ---------------------------------------------------------

    def extract_params(self):
        rows = []
        for sid, kind in sorted(self.source_kind.items()):
            path = self.found[sid]
            text = "\n".join(self.lines[sid])
            if kind == "config":
                ext = os.path.splitext(path)[1].lower()
                if ext in (".yaml", ".yml", ".toml"):
                    tree = parse_yaml_subset(text)
                elif ext == ".json":
                    tree = parse_json_file(text)
                else:
                    tree = {}
                for dotted, value in _leaf_paths(tree):
                    if isinstance(value, (list, dict)):
                        value_s = json.dumps(value, ensure_ascii=False)
                    else:
                        value_s = str(value)
                    line_no = self._find_value_line(sid, dotted.rsplit(".", 1)[-1], value_s)
                    rows.append(self._row(sid, dotted, value_s, "config",
                                          line_no, line_no, target=dotted.split(".")[0]))
            elif kind == "environment":
                for i, key, value in parse_kv_lines(text):
                    dotted = "env.%s" % re.sub(r"\s+", "_", key.lower())
                    rows.append(self._row(sid, dotted, value, "environment",
                                          i, i, target="environment"))
            elif kind == "log":
                rows.extend(self._log_params(sid))
            elif kind == "dataset_card":
                for i, key, value in parse_kv_lines(text):
                    dotted = "dataset.%s" % re.sub(r"\s+", "_", key.lower())
                    rows.append(self._row(sid, dotted, value, "dataset_card",
                                          i, i, target="data"))
            elif kind == "record" and self._is_protocol(sid):
                for i, key, value in parse_kv_lines(text):
                    dotted = "%s.%s" % (sid, re.sub(r"\s+", "_", key.lower()))
                    rows.append(self._row(sid, dotted, value, "record",
                                          i, i, target="eval"))
        return rows

    def _is_protocol(self, sid):
        first = self.lines[sid][0].lstrip("# ").strip() if self.lines[sid] else ""
        return any(w in first.lower() for w in ("协议", "protocol", "评测"))

    def _find_value_line(self, sid, key, value_s):
        """Locate the line where `key: value` appears; -1 when not textual."""
        target = re.escape(key)
        for i, line in enumerate(self.lines[sid], 1):
            if re.search(r"%s\s*:" % target, line, re.I) and value_s[:40] in line:
                return i
        for i, line in enumerate(self.lines[sid], 1):
            if value_s[:40] in line and value_s != "":
                return i
        return 1

    def _row(self, sid, dotted, value, kind, start, end, target=None):
        line = self.lines[sid][start - 1] if 0 < start <= len(self.lines[sid]) else ""
        return {
            "name": dotted,
            "short": short_name(dotted),
            "value": value,
            "unit": guess_unit(dotted, line),
            "target": target or "general",
            "source_kind": kind,
            "source_id": sid,
            "locator": locator(sid, start, end),
            "status": "sourced",
        }

    LOG_OVERRIDE = re.compile(
        r"override|overrid(e|en)|改为|覆盖|winner|use[d]?\s+instead", re.I)
    LOG_ASSIGN = re.compile(
        r"(?:override|set|winner)[^\n]*?([A-Za-z][\w.]{0,30}?)\s*[:=]\s*=?\s*([0-9][\w.+-e]*|[\w.+-]+)",
        re.I)

    def _log_params(self, sid):
        rows = []
        for i, line in enumerate(self.lines[sid], 1):
            m = self.LOG_ASSIGN.search(line)
            if not m:
                continue
            key, value = m.group(1).strip().lower(), m.group(2).strip()
            dotted = "log.%s" % re.sub(r"\s+", "_", key)
            row = self._row(sid, dotted, value, "log", i, i, target="train")
            row["note"] = "override" if self.LOG_OVERRIDE.search(line) else "runtime value"
            rows.append(row)
        return rows

    # -- conflicts ------------------------------------------------------

    @staticmethod
    def _norm_value(value):
        """Compare values modulo formatting noise (brackets, parenthetical notes)."""
        v = str(value).strip().strip("[]\"'")
        v = re.sub(r"[（(].*?[)）]", "", v)
        return re.sub(r"\s+", " ", v).strip().lower()

    @staticmethod
    def detect_conflicts(rows):
        """Same short name, different values -> both rows flagged."""
        by_short = {}
        for row in rows:
            if row["short"] in ("version", "name", "版本", "名称"):
                continue
            by_short.setdefault(row["short"], []).append(row)
        conflicts = []
        for short, group in sorted(by_short.items()):
            values = {Extractor._norm_value(r["value"]) for r in group}
            if len(values) == 1:
                continue
            for row in group:
                row["status"] = "conflict"
                row["conflict_with"] = sorted(
                    "%s=%s (%s)" % (r["name"], r["value"], r["locator"])
                    for r in group if r is not row)
            conflicts.append({
                    "param": short,
                    "values": sorted(values),
                    "rows": [r["locator"] for r in group],
                    "resolution": "needs_confirmation",
                })
        return conflicts

    # -- steps ----------------------------------------------------------

    STEP_LINE = re.compile(r"^(\d+)[.、)]\s*(.+)$")
    FIELD_LINE = re.compile(r"^\s{2,}[-—]?\s*(输入|操作|输出|判断|工具|命令)\s*[:：]\s*(.+)$")

    def extract_steps(self):
        steps = []
        for sid, kind in sorted(self.source_kind.items()):
            if kind not in ("record",):
                continue
            current = None
            for i, line in enumerate(self.lines[sid], 1):
                m = self.STEP_LINE.match(line.strip())
                if m:
                    current = {
                        "n": int(m.group(1)),
                        "action": m.group(2).strip(),
                        "fields": {},
                        "locator": locator(sid, i, i),
                        "source_id": sid,
                    }
                    steps.append(current)
                    continue
                if current is not None:
                    f = self.FIELD_LINE.match(line)
                    if f:
                        current["fields"][f.group(1)] = f.group(2).strip()
                        current["locator"] = locator(sid, int(current["locator"].split("@")[1].split("-")[0]), i)
                    elif line.strip():
                        pass
        steps.sort(key=lambda s: s["n"])
        return steps

    # -- datasets ---------------------------------------------------------

    def extract_datasets(self):
        out = []
        for sid, kind in sorted(self.source_kind.items()):
            if kind != "dataset_card":
                continue
            text = "\n".join(self.lines[sid])
            head = self.lines[sid][0].lstrip("# ").strip() if self.lines[sid] else sid
            card = {"source_id": sid, "name_hint": head, "locator": locator(sid, 1, len(self.lines[sid])),
                    "fields": {}}
            for i, key, value in parse_kv_lines(text):
                card["fields"][key.lower()] = {"value": value, "locator": locator(sid, i, i)}
            out.append(card)
        return out

    # -- controls / baselines ---------------------------------------------

    BASELINE_LINE = re.compile(
        r"(基线|baseline|对照|comparison)[^\n]*", re.I)

    def extract_controls(self):
        out = []
        for sid in sorted(self.source_kind):
            if self.source_kind[sid] == "config":
                continue
            for i, line in enumerate(self.lines[sid], 1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                if self.BASELINE_LINE.search(stripped):
                    out.append({
                        "source_id": sid,
                        "text": line.strip(),
                        "locator": locator(sid, i, i),
                        "source_kind": self.source_kind[sid],
                    })
        return out

    # -- repro: seeds / repeats / commands / code version ------------------

    SEED_LINE = re.compile(r"seed[^\n]*?(\d{4,})", re.I)
    REPEAT_LINE = re.compile(r"(重复|repeats?|runs?\s+per|随机种子|seeds?\b)[^\n]*", re.I)
    CMD_LINE = re.compile(r"^\s{2,}[-—]?\s*(?:命令|command|cmd)\s*[:：]\s*(.+)$")
    COMMIT_LINE = re.compile(r"(commit|tag|版本|version)\b[^\n]*", re.I)

    def extract_repro(self):
        seeds, repeats, commands, versions = [], [], [], []
        for sid in sorted(self.source_kind):
            kind = self.source_kind[sid]
            for i, line in enumerate(self.lines[sid], 1):
                m = self.SEED_LINE.search(line)
                if m:
                    seeds.append({"value": m.group(1), "locator": locator(sid, i, i),
                                  "source_id": sid, "source_kind": kind})
                if self.REPEAT_LINE.search(line):
                    repeats.append({"text": line.strip(), "locator": locator(sid, i, i),
                                    "source_id": sid, "source_kind": kind})
                mcmd = self.CMD_LINE.match(line)
                if mcmd:
                    commands.append({"text": mcmd.group(1).strip(), "locator": locator(sid, i, i),
                                     "source_id": sid, "source_kind": kind})
                if kind == "environment" and self.COMMIT_LINE.search(line):
                    versions.append({"text": line.strip(), "locator": locator(sid, i, i),
                                     "source_id": sid, "source_kind": kind})
        return {"seeds": seeds, "repeats": repeats, "commands": commands, "versions": versions}

    # -- limits -------------------------------------------------------------

    LIMIT_CUE = re.compile(
        r"(失败|发散|排除|mismatch|不一致|不匹配|待确认|待定|未提供|unknown|TODO|FIXME"
        r"|caveat|注意|局限|未验证|无法|缺失|not\s+available)", re.I)

    def extract_limits(self):
        out = []
        for sid in sorted(self.source_kind):
            for i, line in enumerate(self.lines[sid], 1):
                if self.LIMIT_CUE.search(line):
                    out.append({
                        "source_id": sid,
                        "source_kind": self.source_kind[sid],
                        "text": line.strip(),
                        "locator": locator(sid, i, i),
                    })
        return out

    # -- setup ---------------------------------------------------------------

    def extract_setup(self):
        items = []
        for sid, kind in sorted(self.source_kind.items()):
            if kind == "environment":
                for i, line in enumerate(self.lines[sid], 1):
                    if line.strip() and not line.strip().startswith("#"):
                        items.append({"source_id": sid, "text": line.strip(),
                                      "locator": locator(sid, i, i)})
        return items


def extract(input_dir, found):
    """Run all extractors; return the element index with material lines."""
    ex = Extractor(input_dir, found)
    params = ex.extract_params()
    conflicts = ex.detect_conflicts(params)
    index = {
        "materials": {sid: {"path": os.path.relpath(path, input_dir).replace("\\", "/"),
                            "kind": ex.source_kind[sid],
                            "lines": len(ex.lines[sid])}
                      for sid, path in sorted(found.items()) if sid not in ("case", "task")},
        "lines": ex.lines,
        "params": params,
        "conflicts": conflicts,
        "steps": ex.extract_steps(),
        "datasets": ex.extract_datasets(),
        "controls": ex.extract_controls(),
        "repro": ex.extract_repro(),
        "limits": ex.extract_limits(),
        "setup": ex.extract_setup(),
    }
    return index
