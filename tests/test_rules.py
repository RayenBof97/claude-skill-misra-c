import json
import subprocess
import sys

import pytest

from misra_cli import report, rules

EXPECTED_COUNTS = {
    "2004": (142, 0),
    "2023": (200, 21),
    "2025": (201, 22),
}


@pytest.mark.parametrize("edition,counts", EXPECTED_COUNTS.items())
def test_counts(edition, counts):
    data = rules.edition(edition)
    assert (len(data["rules"]), len(data["directives"])) == counts


def test_lookup_matches_the_markdown_table():
    r = rules.get("10.3", "2023")
    assert r["category"] == "Required"
    assert r["decidable"] is True
    assert r["text"].startswith("The value of an expression shall not be assigned")


def test_escaped_pipes_survive_the_markdown_parser():
    assert "&& or ||" in rules.get("13.5", "2023")["text"]


def test_mandatory_rule_is_labelled_mandatory():
    assert rules.get("9.1", "2023")["category"] == "Mandatory"


def test_undecidable_rule():
    assert rules.get("2.2", "2023")["decidable"] is False


def test_directive_lookup_and_label():
    d = rules.get("Dir 4.12", "2023")
    assert d["kind"] == "directive"
    assert d["text"] == "Dynamic memory allocation shall not be used"
    assert rules.label(d) == "Dir 4.12 (Directive, Assisted)"


@pytest.mark.parametrize(
    "given", ["10.3", "Rule 10.3", "rule 10.3", "R10.3", "misra-c2012-10.3"]
)
def test_id_spellings(given):
    assert rules.get(given, "2023")["id"] == "10.3"


def test_2025_renumbering():
    moved = rules.get("5.10", "2025")
    assert moved["renumbered_from"] == "21.2"
    assert moved["text"] == rules.get("21.2", "2023")["text"]
    with pytest.raises(rules.MisraError):
        rules.get("21.2", "2025")


def test_2025_removed_and_added_rules():
    with pytest.raises(rules.MisraError):
        rules.get("11.7", "2025")
    assert rules.get("11.7", "2023")["category"] == "Required"
    assert rules.get("11.11", "2025")["text"].startswith("Pointers shall not")


def test_2025_rewording():
    assert rules.get("16.3", "2025")["text"] == (
        "Every switch-clause shall be appropriately terminated"
    )
    assert rules.get("16.3", "2023")["text"].startswith("An unconditional break")


def test_2004_not_statically_enforceable_rule():
    r = rules.get("1.3", "2004")
    assert r["statically_enforceable"] is False
    assert r["category"] == "Required"


def test_unknown_rule_and_edition():
    with pytest.raises(rules.MisraError):
        rules.get("99.9", "2023")
    with pytest.raises(rules.MisraError):
        rules.edition("2019")


def test_find_filters():
    required = rules.find("2023", category="required", kind="rules")
    assert required and all(r["category"] == "Required" for r in required)
    pointers = rules.find("2023", grep="pointer", kind="rules")
    assert {"11.3", "18.1"} <= {r["id"] for r in pointers}


def test_matrix_has_a_row_per_guideline():
    md = report.matrix("2023", "md")
    body = [l for l in md.splitlines() if l.startswith("| Rule ") or l.startswith("| Dir ")]
    assert len(body) == 221
    csv_out = report.matrix("2023", "csv")
    assert len(csv_out.strip().splitlines()) == 222  # + header


def test_compliance_summary_uses_the_documented_columns():
    # MISRA Compliance:2020 s7.3 names these three columns, and limits which
    # compliance levels each category may claim.
    md = report.matrix("2023", "md")
    assert "| Guideline | MISRA Category | Compliance |" in md
    assert report.PERMITTED["Mandatory"] == ("Compliant",)
    assert "Violations" not in report.PERMITTED["Required"]
    assert "Disapplied" in report.PERMITTED["Advisory"]


def test_enforcement_plan_has_a_row_per_guideline():
    rows = report.enforcement_plan("2023", "csv").strip().splitlines()
    assert rows[0] == "Guideline,MISRA Category,Compiler,Analysis tool,Manual review"
    assert len(rows) == 222  # + header


def test_directive_category_is_left_blank_not_guessed():
    # The public tables this database is built from do not record directive categories.
    row = [l for l in report.matrix("2023", "csv").splitlines() if l.startswith("Dir 1.1")]
    assert row == ["Dir 1.1,,"]


def test_rule_texts_covers_every_rule():
    text = report.rule_texts("2023")
    headers = [l for l in text.splitlines() if l.startswith("Rule ")]
    assert len(headers) == 200
    assert headers[0].startswith("Rule 1.1 Required")


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "misra_cli", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_rule_json():
    out = run_cli("rule", "10.3", "--json")
    assert out.returncode == 0
    assert json.loads(out.stdout)["category"] == "Required"


def test_cli_unknown_rule_exits_2():
    assert run_cli("rule", "99.9").returncode == 2


def test_cli_rules_json_count():
    out = run_cli("rules", "-e", "2025", "--json")
    assert len(json.loads(out.stdout)) == 201
