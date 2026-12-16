#!/usr/bin/env python3
"""Generate src/misra_cli/data/rules.json from the skill's Markdown reference tables.

The Markdown under misra-c/references/ is the single human-editable source of truth.
This script is dev-time only: the generated JSON is committed, so installing the CLI
never needs the Markdown.

Run from the repo root:   python scripts/build_rules.py
CI runs it and then `git diff --exit-code` on the JSON, so editing a rule in Markdown
without rebuilding fails the build.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REFS = REPO / "misra-c" / "references"
OUT = REPO / "src" / "misra_cli" / "data" / "rules.json"

# Expected counts. A parsing slip fails the build instead of shipping silently.
EXPECTED = {
    "2004": {"rules": 142, "directives": 0},
    "2023": {"rules": 200, "directives": 21},
    "2025": {"rules": 201, "directives": 22},
}

CELL_SPLIT = re.compile(r"(?<!\\)\|")
RULE_ID = re.compile(r"^\d+\.\d+$")
DIR_ID = re.compile(r"^Dir\s+(\d+\.\d+)$")


def cells(line: str) -> list[str]:
    """Split one Markdown table row into cells, honouring \\| escapes."""
    parts = CELL_SPLIT.split(line.strip())
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return [p.strip().replace("\\|", "|") for p in parts]


def rows(text: str, section: str | None = None, ncols: int | None = None):
    """Yield table rows, optionally only those under a given `## section` heading."""
    in_section = section is None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if section is not None:
                in_section = stripped.lstrip("#").strip().lower() == section.lower()
            continue
        if not in_section or not stripped.startswith("|"):
            continue
        c = cells(stripped)
        if not c or set("".join(c)) <= set("-: "):  # separator row
            continue
        if c[0] in ("Id", "C:2023"):  # header row
            continue
        if ncols is not None and len(c) < ncols:
            continue
        yield c


def strip_md(s: str) -> str:
    """Drop the bold/quote markers used for emphasis in the delta tables."""
    return s.replace("**", "").strip().strip('"')


def parse_2023(text: str) -> dict:
    out = {"rules": {}, "directives": {}}
    for c in rows(text, "Rules", 4):
        if RULE_ID.match(c[0]):
            out["rules"][c[0]] = {
                "text": c[1],
                "category": c[2],
                "decidable": c[3].lower() == "decidable",
            }
    for c in rows(text, "Directives", 3):
        m = DIR_ID.match(c[0])
        if m:
            out["directives"][m.group(1)] = {"text": c[1], "tool_support": c[2]}
    return out


def parse_2004(text: str) -> dict:
    """2004 has no directives; its category cell may carry an enforceability note."""
    out = {"rules": {}, "directives": {}}
    for c in rows(text, None, 3):
        if not RULE_ID.match(c[0]):
            continue
        category = c[2]
        enforceable = "not statically enforceable" not in category.lower()
        out["rules"][c[0]] = {
            "text": c[1],
            "category": category.split("(")[0].strip(),
            "decidable": enforceable,
            "statically_enforceable": enforceable,
        }
    return out


def parse_2025(base: dict, delta_text: str) -> dict:
    """Apply the delta tables to the C:2023 rule set."""
    out = json.loads(json.dumps(base))  # deep copy

    for c in rows(delta_text, "Rules removed", 2):
        out["rules"].pop(c[0], None)

    for c in rows(delta_text, "Rules renumbered", 3):
        old, new = strip_md(c[0]), strip_md(c[1])
        rule = out["rules"].pop(old, None)
        if rule is None:
            raise SystemExit(f"delta renumbers unknown rule {old}")
        rule["text"] = c[2]
        rule["renumbered_from"] = old
        out["rules"][new] = rule

    for c in rows(delta_text, "Rules added", 4):
        out["rules"][c[0]] = {
            "text": c[1],
            "category": c[2],
            "decidable": c[3].lower() == "decidable",
        }

    for c in rows(delta_text, "Rules reworded", 4):
        out["rules"][c[0]] = {
            "text": c[1],
            "category": c[2],
            "decidable": c[3].lower() == "decidable",
        }

    for c in rows(delta_text, "Directives added", 3):
        m = DIR_ID.match(c[0])
        out["directives"][m.group(1)] = {"text": c[1], "tool_support": c[2]}

    for c in rows(delta_text, "Directives reworded", 3):
        m = DIR_ID.match(c[0])
        out["directives"][m.group(1)] = {"text": c[1], "tool_support": c[2]}

    return out


def sort_ids(d: dict) -> dict:
    def key(i: str):
        a, b = i.split(".")
        return (int(a), int(b))

    return {k: d[k] for k in sorted(d, key=key)}


def main() -> int:
    data_2023 = parse_2023((REFS / "misra-c-2023-rules.md").read_text(encoding="utf-8"))
    data_2004 = parse_2004((REFS / "misra-c-2004-rules.md").read_text(encoding="utf-8"))
    data_2025 = parse_2025(
        data_2023, (REFS / "misra-c-2025-delta.md").read_text(encoding="utf-8")
    )

    db = {"2004": data_2004, "2023": data_2023, "2025": data_2025}
    for edition in db:
        db[edition]["rules"] = sort_ids(db[edition]["rules"])
        db[edition]["directives"] = sort_ids(db[edition]["directives"])

    problems = []
    for edition, want in EXPECTED.items():
        for kind, n in want.items():
            got = len(db[edition][kind])
            if got != n:
                problems.append(f"  {edition} {kind}: expected {n}, parsed {got}")
    if problems:
        print("rule database does not match the expected counts:", file=sys.stderr)
        print("\n".join(problems), file=sys.stderr)
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(db, indent=1, ensure_ascii=False, sort_keys=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    for edition in ("2004", "2023", "2025"):
        print(
            f"{edition}: {len(db[edition]['rules'])} rules, "
            f"{len(db[edition]['directives'])} directives"
        )
    print(f"wrote {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
