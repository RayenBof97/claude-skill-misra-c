"""Emitters: the MISRA Compliance:2020 artefacts, and the rule-texts file cppcheck needs."""
from __future__ import annotations

import csv
import io

from . import rules

# MISRA Compliance:2020 section 7.3: which compliance levels a guideline may claim,
# decided by its MISRA category. Mandatory can only ever be Compliant.
PERMITTED = {
    "Mandatory": ("Compliant",),
    "Required": ("Compliant", "Deviations"),
    "Advisory": ("Compliant", "Deviations", "Violations", "Disapplied"),
}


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


def _ident(e: dict) -> str:
    return ("Dir " if e["kind"] == "directive" else "Rule ") + e["id"]


def _category(e: dict) -> str:
    # Directives have MISRA categories too, but the public tool-vendor tables this
    # database is built from do not carry them, so the cell is left for the project
    # to fill in from the MISRA document rather than guessed at.
    return e.get("category") or ""


def _emit(title: str, legend: list[str], headers: list[str], rows, fmt: str) -> str:
    if fmt == "csv":
        buf = io.StringIO(newline="")
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(headers)
        w.writerows(rows)
        return buf.getvalue()
    if fmt != "md":
        raise rules.MisraError(f"unknown format {fmt!r}; use md or csv")
    out = [title, ""] + legend + [
        "",
        "| " + " | ".join(headers) + " |",
        "|" + "|".join(["---"] * len(headers)) + "|",
    ]
    for cells in rows:
        out.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return "\n".join(out) + "\n"


def matrix(edition_name: str | None = None, fmt: str = "md") -> str:
    """A guideline compliance summary (GCS) skeleton, per MISRA Compliance:2020 s7.3.

    One row per guideline, with the Compliance column left for the project to fill in.
    """
    ed = edition_name or rules.DEFAULT_EDITION
    entries = rules.find(edition_name, kind="all")
    headers = ["Guideline", "MISRA Category", "Compliance"]
    rows = [[_ident(e), _category(e), ""] for e in entries]
    legend = [
        f"Produced at the conclusion of a project to record the compliance level claimed "
        f"for every one of the {len(entries)} MISRA C:{ed} guidelines.",
        "",
        "Permitted values for the Compliance column, by MISRA category:",
        "",
        "| MISRA Category | Compliance levels that may be claimed |",
        "|---|---|",
    ] + [
        f"| {cat} | {', '.join(vals)} |" for cat, vals in PERMITTED.items()
    ] + [
        "",
        "Compliant: no violations. Deviations: violations, all covered by deviation records.",
        "Violations: violations not covered by deviations. Disapplied: compliance was not checked.",
        "A guideline re-categorized by the project is recorded here at its re-categorized level.",
        "",
        "Directive rows have an empty category: the public tables this tool is built from do",
        "not record it. Fill those in from the MISRA document before claiming compliance.",
    ]
    return _emit(f"# Guideline compliance summary — MISRA C:{ed}", legend, headers, rows, fmt)


def enforcement_plan(edition_name: str | None = None, fmt: str = "md") -> str:
    """A guideline enforcement plan (GEP) skeleton, per MISRA Compliance:2020 s3.3.

    One row per guideline, recording how compliance with it is to be checked.
    """
    ed = edition_name or rules.DEFAULT_EDITION
    entries = rules.find(edition_name, kind="all")
    headers = ["Guideline", "MISRA Category", "Compiler", "Analysis tool", "Manual review"]
    rows = [[_ident(e), _category(e), "", "", ""] for e in entries]
    legend = [
        "Records how compliance with each guideline is to be checked, so that an acquirer "
        "can assess the suitability and robustness of the checking undertaken.",
        "",
        "Put the message or warning number in the column of the tool that detects a violation; "
        "name the review procedure where no tool can check the guideline. The document's own "
        "example has a column per tool, so add columns if the project uses more than one.",
        "",
        "Record alongside this plan, for every tool named: its version, its configuration files, "
        "the options used to invoke it, and evidence that it detects what it is relied on to detect.",
    ]
    return _emit(f"# Guideline enforcement plan — MISRA C:{ed}", legend, headers, rows, fmt)
