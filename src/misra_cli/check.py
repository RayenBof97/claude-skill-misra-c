"""Run cppcheck's MISRA addon and turn its output into labelled findings.

We do not implement a C parser. cppcheck already has one, and its misra addon covers
roughly the decidable subset of the guidelines. What this module adds is the part
cppcheck cannot do: joining each finding to the rule database so it carries a category
and a decidability, filtering by category, and emitting machine-readable output.
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import report, rules

SEP = "\x1f"  # unit separator: cannot appear in a path or a cppcheck message
TEMPLATE = SEP.join(["{file}", "{line}", "{column}", "{severity}", "{id}", "{message}"])
FINDING_ID = re.compile(r"misra[-_]c?2?0?1?2?[-_](\d+\.\d+)", re.I)
# Messages that mean the run did not happen, not that the code is clean.
FATAL = re.compile(
    r"failed to load|installation is broken|did not find addon|could not find addon|"
    r"python.*not found|no such file or directory|internal error",
    re.I,
)
ADDON_HELP = """cppcheck cannot find its MISRA addon (addons/misra.py).

Some cppcheck packages - the Windows winget build among them - ship the binary
without the Python addons. Fix it either way:

  * install a build that includes them (the official installer from
    https://cppcheck.sourceforge.io/, or `apt`/`brew` on Linux and macOS), or
  * fetch misra.py for your cppcheck version and point at it:
        misra check src/ --addon-script path/to/misra.py
    (or set MISRA_ADDON_SCRIPT once in your environment)"""

INSTALL_HINT = {
    "Windows": "winget install Cppcheck.Cppcheck",
    "Darwin": "brew install cppcheck",
    "Linux": "sudo apt install cppcheck   (or your distro's package)",
}


class CppcheckMissing(rules.MisraError):
    pass


def find_cppcheck(explicit: str | None = None) -> str:
    """--cppcheck, then $CPPCHECK, then PATH, then the usual Windows install dir."""
    for candidate in (explicit, os.environ.get("CPPCHECK")):
        if candidate:
            if Path(candidate).is_file() or shutil.which(candidate):
                return candidate
            raise CppcheckMissing(f"cppcheck not found at {candidate!r}")
    found = shutil.which("cppcheck")
    if found:
        return found
    for guess in (
        r"C:\Program Files\Cppcheck\cppcheck.exe",
        r"C:\Program Files (x86)\Cppcheck\cppcheck.exe",
    ):
        if Path(guess).is_file():
            return guess
    raise CppcheckMissing(
        "cppcheck is not installed or not on PATH.\n"
        f"Install it with:  {INSTALL_HINT.get(platform.system(), 'install cppcheck')}\n"
        "Then re-run, or pass --cppcheck /path/to/cppcheck."
    )


def version(cppcheck: str) -> str:
    out = subprocess.run(
        [cppcheck, "--version"], capture_output=True, text=True, check=False
    )
    return (out.stdout or out.stderr).strip()


def _renames(edition_name: str) -> dict[str, str]:
    """cppcheck reports 2012-series numbers; map them to this edition's numbering."""
    mapping = {}
    for num, entry in rules.edition(edition_name)["rules"].items():
        old = entry.get("renumbered_from")
        if old:
            mapping[old] = num
    return mapping


def find_addon_script(exe: str, explicit: str | None = None) -> str:
    """Which misra addon to run: an explicit path, one beside cppcheck, or 'misra'.

    Plain 'misra' lets cppcheck resolve the addon from its own install, which is what
    works on Linux and macOS. Windows packages often omit addons/, hence the override.
    """
    for candidate in (explicit, os.environ.get("MISRA_ADDON_SCRIPT")):
        if candidate:
            if not Path(candidate).is_file():
                raise rules.MisraError(f"no misra addon script at {candidate!r}")
            return str(Path(candidate).resolve())
    beside = Path(exe).resolve().parent / "addons" / "misra.py"
    if beside.is_file():
        return str(beside)
    return "misra"


def run(
    paths: list[str],
    edition_name: str | None = None,
    categories: list[str] | None = None,
    cppcheck: str | None = None,
    extra_args: list[str] | None = None,
    addon_script: str | None = None,
) -> tuple[list[dict], list[str]]:
    """Returns (findings, notes). Each finding carries file/line/rule/category/text."""
    edition_name = str(edition_name or rules.DEFAULT_EDITION)
    if edition_name == "2004":
        raise rules.MisraError(
            "cppcheck's addon implements the 2012-series numbering, which MISRA C:2023 "
            "and C:2025 share. `misra check` therefore supports --edition 2023 or 2025; "
            "2004 remains available for `misra rule` and `misra matrix`."
        )

    exe = find_cppcheck(cppcheck)
    missing = [p for p in paths if not Path(p).exists()]
    if missing:
        raise rules.MisraError("no such path: " + ", ".join(missing))

    with tempfile.TemporaryDirectory(prefix="misra-cli-") as tmp:
        texts = Path(tmp) / "rule-texts.txt"
        texts.write_text(report.rule_texts(edition_name), encoding="utf-8")
        addon = Path(tmp) / "misra.json"
        addon.write_text(
            json.dumps(
                {
                    "script": find_addon_script(exe, addon_script),
                    "args": [f"--rule-texts={texts}"],
                }
            ),
            encoding="utf-8",
        )

        cmd = [
            exe,
            f"--addon={addon}",
            "--enable=style",
            "--inline-suppr",
            "--quiet",
            f"--template={TEMPLATE}",
            *(extra_args or []),
            *paths,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)

    findings, notes = parse_output(proc.stderr or "", edition_name)

    # cppcheck exits 0 even when it reports violations, so a non-zero code means the
    # run itself failed. Never report "no violations" for a run that did not happen.
    # cppcheck reports some setup failures on stdout, not stderr.
    complaints = notes + [l.strip() for l in (proc.stdout or "").splitlines() if l.strip()]
    fatal = [n for n in complaints if FATAL.search(n)]
    if proc.returncode != 0 or fatal:
        detail = "\n  ".join(fatal or complaints or ["(no output)"])
        message = (
            f"cppcheck failed (exit {proc.returncode}); no results to report.\n  {detail}"
        )
        if any("addon" in n.lower() for n in fatal):
            message += "\n\n" + ADDON_HELP
        raise rules.MisraError(message)

    if categories:
        wanted = {c.lower() for c in categories}
        findings = [f for f in findings if f["category"].lower() in wanted]

    findings.sort(key=lambda f: (f["file"], f["line"], f["rule"]))
    return findings, notes


def parse_output(stderr: str, edition_name: str) -> tuple[list[dict], list[str]]:
    """Turn cppcheck's --template output into findings joined to the rule database.

    Split out from run() so it can be tested without cppcheck installed.
    """
    renames = _renames(edition_name)
    findings: list[dict] = []
    notes: list[str] = []
    for line in stderr.splitlines():
        if SEP not in line:
            if line.strip():
                notes.append(line.strip())
            continue
        file, lineno, col, severity, ident, message = line.split(SEP, 5)
        m = FINDING_ID.search(ident)
        if not m:
            continue  # a non-MISRA cppcheck diagnostic
        num = renames.get(m.group(1), m.group(1))
        try:
            entry = rules.get(num, edition_name)
        except rules.MisraError:
            entry = {
                "id": num,
                "kind": "rule",
                "text": message,
                "category": "Unknown",
                "decidable": True,
            }
        findings.append(
            {
                "file": file,
                "line": int(lineno or 0),
                "column": int(col or 0),
                "rule": num,
                "kind": entry["kind"],
                "category": entry.get("category", "Unknown"),
                "decidable": entry.get("decidable", True),
                "text": entry["text"],
                "cppcheck_id": ident,
                "cppcheck_severity": severity,
            }
        )
    return findings, notes


def format_text(findings: list[dict], edition_name: str) -> str:
    if not findings:
        return (
            f"No MISRA C:{edition_name} violations found by cppcheck in the selected "
            "categories.\nThis is not a compliance claim: the addon covers roughly the "
            "decidable subset of the\nguidelines, and every directive still needs review."
        )
    lines = []
    for f in findings:
        decidability = "Decidable" if f["decidable"] else "Undecidable"
        lines.append(
            f"{f['file']}:{f['line']}:{f['column']}  "
            f"Rule {f['rule']} ({f['category']}, {decidability})\n    {f['text']}"
        )
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["category"]] = counts.get(f["category"], 0) + 1
    summary = ", ".join(f"{n} {c}" for c, n in sorted(counts.items()))
    lines.append(f"\n{len(findings)} violation(s): {summary}")
    return "\n".join(lines)


def worst_category(findings: list[dict]) -> str | None:
    for category in ("Mandatory", "Required", "Advisory"):
        if any(f["category"] == category for f in findings):
            return category
    return "Unknown" if findings else None


def doctor(cppcheck: str | None = None) -> int:
    print(f"python    {sys.version.split()[0]}  ({sys.executable})")
    db = rules.database()
    for ed in rules.EDITIONS:
        print(
            f"rules     MISRA C:{ed}: {len(db[ed]['rules'])} rules, "
            f"{len(db[ed]['directives'])} directives"
        )
    try:
        exe = find_cppcheck(cppcheck)
    except CppcheckMissing as exc:
        print(f"cppcheck  NOT FOUND\n\n{exc}")
        return 2
    print(f"cppcheck  {version(exe)}  ({exe})")
    print("\nReady: `misra check <paths>` will run.")
    return 0
