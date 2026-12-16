"""The MISRA rule database: load, look up, filter.

The data is generated from the skill's Markdown tables by scripts/build_rules.py.
Rule text here is a paraphrase taken from publicly published tool-vendor enforcement
tables, not from the MISRA documents themselves.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data" / "rules.json"
EDITIONS = ("2004", "2023", "2025")
DEFAULT_EDITION = "2023"
CATEGORIES = ("Mandatory", "Required", "Advisory")


class MisraError(Exception):
    """Something the user can fix: unknown edition, unknown rule."""


@lru_cache(maxsize=None)
def database() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def edition(name: str | None = None) -> dict:
    name = str(name or DEFAULT_EDITION)
    db = database()
    if name not in db:
        raise MisraError(f"unknown edition {name!r}; known: {', '.join(EDITIONS)}")
    return db[name]


def normalise_id(rule_id: str) -> tuple[str, str]:
    """'Rule 10.3' / '10.3' / 'Dir 4.12' / 'D4.12' -> ('rules'|'directives', '10.3')."""
    s = rule_id.strip().lower().replace("misra-c2012-", "")
    kind = "rules"
    for prefix in ("directive", "dir.", "dir", "d"):
        if s.startswith(prefix):
            rest = s[len(prefix) :].strip(" .-")
            if rest and rest[0].isdigit():
                kind, s = "directives", rest
                break
    else:
        for prefix in ("rule", "r"):
            if s.startswith(prefix):
                rest = s[len(prefix) :].strip(" .-")
                if rest and rest[0].isdigit():
                    s = rest
                    break
    return kind, s.strip()


def get(rule_id: str, edition_name: str | None = None) -> dict:
    """One rule or directive, as a dict with 'id', 'kind' and 'edition' filled in."""
    kind, num = normalise_id(rule_id)
    ed = edition(edition_name)
    entry = ed[kind].get(num)
    if entry is None:
        other = "directives" if kind == "rules" else "rules"
        if num in ed[other]:
            kind, entry = other, ed[other][num]
        else:
            label = "Dir " + num if kind == "directives" else num
            raise MisraError(
                f"no {label} in MISRA C:{edition_name or DEFAULT_EDITION}"
            )
    return {
        "id": num,
        "kind": "directive" if kind == "directives" else "rule",
        "edition": str(edition_name or DEFAULT_EDITION),
        **entry,
    }


def find(
    edition_name: str | None = None,
    category: str | None = None,
    grep: str | None = None,
    kind: str = "all",
) -> list[dict]:
    """Every rule/directive matching the filters, in rule-number order."""
    ed = edition(edition_name)
    wanted_kinds = ("rules", "directives") if kind == "all" else (kind,)
    out = []
    for k in wanted_kinds:
        for num, entry in ed[k].items():
            if category and entry.get("category", "").lower() != category.lower():
                continue
            if grep and grep.lower() not in entry["text"].lower():
                continue
            out.append(
                {
                    "id": num,
                    "kind": "directive" if k == "directives" else "rule",
                    "edition": str(edition_name or DEFAULT_EDITION),
                    **entry,
                }
            )
    return out


def label(entry: dict) -> str:
    """'Rule 10.3 (Required, Decidable)' — the prefix used in every human-facing line."""
    name = ("Dir " if entry["kind"] == "directive" else "Rule ") + entry["id"]
    if entry["kind"] == "directive":
        return f"{name} (Directive, {entry.get('tool_support', 'Assisted')})"
    bits = [entry.get("category", "?")]
    if "decidable" in entry:
        bits.append("Decidable" if entry["decidable"] else "Undecidable")
    return f"{name} ({', '.join(bits)})"
