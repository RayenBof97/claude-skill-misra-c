"""Parsing and joining are tested without cppcheck; the end-to-end test skips without it."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from misra_cli import check, rules

FIXTURE = Path(__file__).parent / "fixtures" / "violations.c"


def line(file, lineno, col, severity, ident, message):
    return check.SEP.join([file, str(lineno), str(col), severity, ident, message])


def test_parse_joins_findings_to_the_rule_database():
    stderr = line("src/a.c", 42, 5, "style", "misra-c2012-10.3", "misra violation")
    findings, notes = check.parse_output(stderr, "2023")
    assert notes == []
    assert len(findings) == 1
    f = findings[0]
    assert (f["file"], f["line"], f["rule"]) == ("src/a.c", 42, "10.3")
    assert f["category"] == "Required"
    assert f["decidable"] is True
    # the text comes from our database, not from cppcheck's message
    assert f["text"].startswith("The value of an expression shall not be assigned")


def test_parse_ignores_non_misra_diagnostics():
    stderr = "\n".join(
        [
            line("a.c", 1, 1, "style", "unusedVariable", "Unused variable: x"),
            line("a.c", 2, 1, "style", "misra-c2012-7.1", "misra violation"),
        ]
    )
    findings, _ = check.parse_output(stderr, "2023")
    assert [f["rule"] for f in findings] == ["7.1"]


def test_parse_keeps_unrecognised_output_as_notes():
    findings, notes = check.parse_output("cppcheck: something happened\n", "2023")
    assert findings == []
    assert notes == ["cppcheck: something happened"]


def test_cppcheck_2012_numbers_are_translated_to_2025():
    """cppcheck reports the 2012-series number; C:2025 renumbered two of them."""
    stderr = line("a.c", 3, 1, "style", "misra-c2012-21.2", "misra violation")
    findings_2023, _ = check.parse_output(stderr, "2023")
    findings_2025, _ = check.parse_output(stderr, "2025")
    assert findings_2023[0]["rule"] == "21.2"
    assert findings_2025[0]["rule"] == "5.10"
    assert findings_2025[0]["text"] == findings_2023[0]["text"]


def test_unknown_rule_number_does_not_crash_the_run():
    stderr = line("a.c", 1, 1, "style", "misra-c2012-99.9", "misra violation")
    findings, _ = check.parse_output(stderr, "2023")
    assert findings[0]["category"] == "Unknown"


def test_worst_category():
    assert check.worst_category([]) is None
    assert check.worst_category([{"category": "Advisory"}]) == "Advisory"
    assert (
        check.worst_category([{"category": "Advisory"}, {"category": "Mandatory"}])
        == "Mandatory"
    )


def test_format_text_never_claims_compliance():
    out = check.format_text([], "2023")
    assert "not a compliance claim" in out
    assert "compliant" not in out.lower().replace("not a compliance claim", "")


def test_check_rejects_2004():
    with pytest.raises(rules.MisraError, match="2012-series"):
        check.run(["x.c"], "2004")


def test_missing_cppcheck_message_names_the_install_command(monkeypatch):
    monkeypatch.setattr(check.shutil, "which", lambda _: None)
    monkeypatch.setattr(check.Path, "is_file", lambda _self: False)
    monkeypatch.delenv("CPPCHECK", raising=False)
    with pytest.raises(check.CppcheckMissing, match="cppcheck"):
        check.find_cppcheck()


def cppcheck_works() -> bool:
    """A usable cppcheck AND its misra addon: some packages ship without addons/."""
    try:
        check.find_cppcheck()   # same discovery the tool uses, not just PATH
    except rules.MisraError:
        return False
    out = subprocess.run(
        [sys.executable, "-m", "misra_cli", "check", str(FIXTURE), "--format", "json"],
        capture_output=True,
        text=True,
    )
    return out.returncode in (0, 1)


needs_cppcheck = pytest.mark.skipif(
    not cppcheck_works(), reason="cppcheck not installed or not working"
)


@needs_cppcheck
def test_end_to_end_finds_the_planted_violations():
    out = subprocess.run(
        [sys.executable, "-m", "misra_cli", "check", str(FIXTURE), "--format", "json"],
        capture_output=True,
        text=True,
    )
    assert out.returncode == 1, out.stderr
    data = json.loads(out.stdout)
    assert data["compliance_claim"] is False
    found = {f["rule"] for f in data["findings"]}
    # a conservative subset: these are squarely inside the addon's coverage
    assert {"7.1", "10.3", "16.3"} <= found
    assert all(f["category"] for f in data["findings"])


@needs_cppcheck
def test_category_filter_narrows_the_report():
    def run(categories):
        out = subprocess.run(
            [
                sys.executable, "-m", "misra_cli", "check", str(FIXTURE),
                "--categories", categories, "--format", "json",
            ],
            capture_output=True,
            text=True,
        )
        return json.loads(out.stdout)["findings"]

    everything = run("mandatory,required,advisory")
    required_only = run("mandatory,required")
    assert len(required_only) <= len(everything)
    assert all(f["category"] in ("Mandatory", "Required") for f in required_only)
