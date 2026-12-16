"""Emitters: the compliance matrix, and the rule-texts file cppcheck's addon needs."""
from __future__ import annotations

import csv
import io

from . import rules


def rule_texts(edition_name: str | None = None) -> str:
    """The --rule-texts file for cppcheck's MISRA addon.

    cppcheck ships without rule text because MISRA does not permit redistributing it;
    what we supply here are our own paraphrases from public tool-vendor tables.
    """
    lines = []
    for entry in rules.find(edition_name, kind="rules"):
        lines.append(f"Rule {entry['id']} {entry.get('category', 'Required')}")
        lines.append(entry["text"])
    return "\n".join(lines) + "\n"


def matrix(edition_name: str | None = None, fmt: str = "md") -> str:
    """A compliance-matrix skeleton: one row per guideline, decision columns left blank.

    A claim of MISRA compliance needs one of these filled in for the whole rule set.
    """
    entries = rules.find(edition_name, kind="all")
    headers = [
        "Id",
        "Category",
        "Analysis",
        "Description",
        "Compliance",
        "Justification",
    ]

    def row(e: dict) -> list[str]:
        if e["kind"] == "directive":
            ident, analysis = "Dir " + e["id"], e.get("tool_support", "Assisted")
            category = "Directive"
        else:
            ident = "Rule " + e["id"]
            category = e.get("category", "")
            analysis = "Decidable" if e.get("decidable") else "Undecidable"
        return [ident, category, analysis, e["text"], "", ""]

    if fmt == "csv":
        buf = io.StringIO(newline="")
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(headers)
        w.writerows(row(e) for e in entries)
        return buf.getvalue()

    if fmt != "md":
        raise rules.MisraError(f"unknown format {fmt!r}; use md or csv")

    out = [
        f"# MISRA C:{edition_name or rules.DEFAULT_EDITION} compliance matrix",
        "",
        "Fill in Compliance with Compliant / Deviation / Disapplied / Not applicable.",
        "A deviation needs a justification; a Mandatory rule may not be deviated.",
        "",
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|",
    ]
    for e in entries:
        cells = [c.replace("|", "\\|") for c in row(e)]
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"
