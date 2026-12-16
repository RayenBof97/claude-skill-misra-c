# MISRA C — a Claude Skill and a CLI

<p align="center">
  <a href="https://github.com/RayenBof97/claude-skill-misra-c/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/RayenBof97/claude-skill-misra-c/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI"></a>
  <img src="https://img.shields.io/badge/MISRA%20C-2004%20%7C%202023%20%7C%202025-0b5394?style=for-the-badge" alt="MISRA C editions">
  <img src="https://img.shields.io/badge/Rules-200%20%2B%2021%20directives-1a7f37?style=for-the-badge" alt="Rule count">
  <img src="https://img.shields.io/badge/Claude-Skill-d97757?style=for-the-badge" alt="Claude Skill">
  <img src="https://img.shields.io/badge/CLI-Python%203.11%2B-3776ab?style=for-the-badge&logo=python&logoColor=white" alt="Python CLI">
  <img src="https://img.shields.io/badge/Domain-Embedded%20C-555?style=for-the-badge&logo=c&logoColor=white" alt="Embedded C">
</p>

<p align="center">
  <b>Write, review and fix embedded C against the MISRA C coding standards.</b><br>
  Two halves, usable together or apart.
</p>

| | What it is | Who runs it |
|---|---|---|
| **`misra-c/`** | A [Claude Skill](https://docs.claude.com/en/docs/claude-code/skills): rule tables, a review method, common fixes, a deviation template | Claude, when your prompt touches MISRA |
| **`misra` CLI** | A deterministic tool: rule lookup, cppcheck-backed violation checking, compliance matrices | You, your CI, and Claude |

The CLI exists because looking a rule up and running a checker are *deterministic* work. A
language model doing them is slower, costlier and less repeatable than a program. The skill
is told to call the CLI when it is installed and to keep its tokens for the part that needs
judgment — explaining a finding, writing the fix, drafting a deviation.

What that is worth, measured on this repo (≈3.7 chars/token):

| Job | Reading the tables | Calling the CLI |
|---|---|---|
| Quote one rule | ~7,200 tokens | **~53** |
| Review a C file | ~8,200 tokens, before the file itself | **0** — findings arrive already labelled |
| Compliance matrix | ~10,000 tokens, hand-transcribed | **0** — written straight to disk |

And the results stop varying run to run.

---

## Install

```bash
git clone https://github.com/RayenBof97/claude-skill-misra-c.git
cd claude-skill-misra-c
```

**The skill** (Claude reads it):

```bash
cp -r misra-c ~/.claude/skills/            # all projects
# or: cp -r misra-c <your-project>/.claude/skills/
```

<details>
<summary>Windows / PowerShell</summary>

```powershell
Copy-Item -Recurse misra-c "$env:USERPROFILE\.claude\skills\"
```
</details>

**The CLI** (you, CI and Claude run it):

```bash
pip install git+https://github.com/RayenBof97/claude-skill-misra-c
misra doctor          # or: python -m misra_cli doctor
```

`python -m misra_cli` always works; the short `misra` form needs Python's scripts
directory on your `PATH`. For `misra check` you also need cppcheck:

| | |
|---|---|
| Windows | `winget install Cppcheck.Cppcheck` |
| macOS | `brew install cppcheck` |
| Debian/Ubuntu | `sudo apt install cppcheck` |

`misra doctor` tells you what is missing.

> **Windows note.** cppcheck's MISRA checking is a Python addon (`addons/misra.py`), and
> the winget package ships the binary without it. If `misra check` says *"Did not find
> addon misra.py"*, fetch the addon for **your** cppcheck version (`cppcheck --version`)
> and point at it — no admin needed:
>
> ```powershell
> $v = "2.23.0"                       # must match your cppcheck
> $d = "$env:LOCALAPPDATA\cppcheck-addons"
> New-Item -ItemType Directory -Force $d | Out-Null
> "misra.py","misra_9.py","cppcheckdata.py" | ForEach-Object {
>   Invoke-WebRequest "https://raw.githubusercontent.com/danmar/cppcheck/$v/addons/$_" -OutFile "$d\$_"
> }
> setx MISRA_ADDON_SCRIPT "$d\misra.py"
> ```
>
> Then reopen the shell and run `misra doctor`. Per-run alternative:
> `misra check src/ --addon-script path\to\misra.py`.
> `misra rule`, `misra rules` and `misra matrix` need none of this.

---

## The CLI

| Command | Does | Needs cppcheck |
|---|---|---|
| `misra rule 10.3 [-e 2023] [--json]` | One rule: text, category, decidability | no |
| `misra rules [--category required] [--grep pointer] [--json]` | Filtered list | no |
| `misra check src/ [--categories mandatory,required] [--format json]` | Violations, labelled with category | **yes** |
| `misra matrix [-e 2025] [--format md\|csv] -o FILE` | Compliance-matrix skeleton | no |
| `misra rule-texts -o FILE` | The rule-texts file cppcheck's addon needs | no |
| `misra doctor` | What is installed, and what to install | no |

```console
$ misra rule 10.3
Rule 10.3 (Required, Decidable)  [MISRA C:2023]
The value of an expression shall not be assigned to an object with a narrower essential
type or of a different essential type category

$ misra rule 5.10 -e 2025
Rule 5.10 (Required, Decidable)  [MISRA C:2025]
A reserved identifier or reserved macro name shall not be declared
(was Rule 21.2 in C:2023)

$ misra check tests/fixtures/violations.c
tests/fixtures/violations.c:6:19  Rule 7.1 (Required, Decidable)
    Octal constants shall not be used
tests/fixtures/violations.c:9:0  Rule 20.7 (Required, Decidable)
    Expressions resulting from the expansion of macro parameters shall be enclosed in parentheses
tests/fixtures/violations.c:17:19  Rule 10.3 (Required, Decidable)
    The value of an expression shall not be assigned to an object with a narrower essential type or of a different essential type category
tests/fixtures/violations.c:25:9  Rule 15.5 (Advisory, Decidable)
    A function should have a single point of exit at the end
tests/fixtures/violations.c:32:9  Rule 16.3 (Required, Decidable)
    An unconditional break statement shall terminate every switch-clause

10 violation(s): 2 Advisory, 8 Required
```

*(abridged — that is real output from CI, not a mock-up)*

Exit codes — `0` clean, `1` violations found, `2` the run failed. That makes it a CI gate
or a pre-commit hook, not just something Claude calls:

```yaml
- run: misra check src/ --categories mandatory,required
```

A `2` never masquerades as a clean run. If cppcheck is missing or its installation is
broken, you get an error, not "no violations found".

### Editions

`misra check` supports `-e 2023` (default) and `-e 2025`; cppcheck's addon implements the
2012-series numbering that both share, and the two rules C:2025 renumbered
(`21.1`→`20.15`, `21.2`→`5.10`) are translated for you. C:2004 is available for `rule`,
`rules` and `matrix`.

---

## The skill

Claude loads it on demand — when you mention MISRA, a rule number, ISO 26262 / IEC 61508 /
DO-178C, or ask whether some C is compliant. Force it with `/misra-c`.

```mermaid
flowchart TD
    A["You ask something about C"] --> B{"Mentions MISRA, a rule number,<br/>or safety-critical C?"}
    B -- no --> Z["Normal Claude. Skill stays unloaded."]
    B -- yes --> C["Loads SKILL.md"]
    C --> D{"Is the misra CLI installed?"}
    D -- yes --> E["misra check / misra rule<br/>deterministic, cheap, repeatable"]
    D -- no --> F["Falls back to the Markdown tables"]
    E & F --> G["file:line — Rule X.Y (Required, Decidable)<br/>what is wrong → concrete fix"]
    G --> H{"Undecidable rule<br/>or a Directive?"}
    H -- yes --> I["Flagged: needs review<br/>or a deviation record"]
    H -- no --> J["Fix applied or proposed"]
```

Example prompts:

> *Review `drivers/can.c` against MISRA C:2023, Mandatory and Required only.*
> *What does Rule 10.3 say, and is it Required?*
> *Write a lock-free ring buffer for a Cortex-M4, MISRA C:2025 compliant.*
> *This file was written for MISRA C:2004. What breaks under C:2023?*
> *I need an integer-to-pointer cast at `mmio.c:88`. Write me the deviation record.*

To apply it to every C file in a project, add one line to that project's `CLAUDE.md`:

```markdown
All C in this repo must be MISRA C:2023 compliant — use the misra-c skill.
```

---

## What it changes in generated code

<table>
<tr><th>Typical C</th><th>MISRA C</th></tr>
<tr><td>

```c
if (ptr)
    foo();

uint16_t c = a + b;

#define SQ(x) x * x

if (idx < count) { }

int n = 100;
```
</td><td>

```c
if (ptr != NULL)
{
    foo();
}

uint16_t c = (uint16_t)a + (uint16_t)b;

#define SQ(x) ((x) * (x))

if ((idx >= 0) && ((uint32_t)idx < count)) { }

uint32_t n = 100U;
```
</td></tr>
</table>

Plus, by default: fixed-width `<stdint.h>` types (Dir 4.6), no dynamic allocation
(Dir 4.12 / Rule 21.3), no `<stdio.h>` / `<stdlib.h>` process calls (Rules 21.6–21.12),
`switch` with `default` and terminated clauses (Rules 16.1–16.7), `static` on everything
file-local (Rules 8.7–8.8).

---

## Layout

```
misra-c/                                # the skill
├── SKILL.md                            # method, defaults, deviation template
└── references/
    ├── misra-c-2023-rules.md           # 200 rules + 21 directives   <- source of truth
    ├── misra-c-2025-delta.md           # changes 2023 -> 2025        <- source of truth
    ├── misra-c-2004-rules.md           # 142 legacy rules            <- source of truth
    └── common-violations.md            # the patterns behind most findings
src/misra_cli/                          # the CLI
├── rules.py  check.py  report.py  __main__.py
└── data/rules.json                     # GENERATED from the Markdown above
scripts/build_rules.py                  # the generator
tests/                                  # pytest; the cppcheck tests skip without it
```

The rule database is **generated from the skill's own Markdown tables**, and C:2025 is
generated by applying the delta to the C:2023 table. CI regenerates `rules.json` and fails
on any diff, so the tool and the documentation cannot drift apart. Edit the Markdown, then:

```bash
python scripts/build_rules.py
```

---

## Limits — read this before using it for a safety case

- **Neither half is a certified static analyser.** A compliance claim needs a qualified
  tool: Perforce QAC, LDRA, Polyspace, PC-lint Plus, Parasoft C/C++test.
- **cppcheck's MISRA addon covers roughly the decidable subset** of the guidelines.
  `misra check` reports what it can prove and never prints "compliant"; undecidable rules
  and every directive still need human review.
- **Rule texts are paraphrases** from publicly published tool enforcement tables, not the
  MISRA documents. The official PDFs carry the Amplification, Rationale and Exception text
  for every rule, and formal work needs them: [misra.org.uk](https://www.misra.org.uk/).
- **No logo is reproduced here.** "MISRA", "MISRA C" and "MISRA C++" are registered
  trademarks of The MISRA Consortium Limited. This is an unofficial, independent project
  with no affiliation to or endorsement from MISRA.

## Licence

[MIT](LICENSE) — the skill files and the CLI in this repository.

The MISRA guidelines themselves are **not** covered by it.

## Contributing

Corrections to rule text, category or decidability are very welcome — open an issue with
the edition, the rule number and the official wording. Edit the Markdown table, run
`python scripts/build_rules.py`, and commit both.
