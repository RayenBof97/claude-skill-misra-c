# MISRA C — a Claude Skill and a CLI

<p align="center">
  <a href="https://github.com/RayenBof97/claude-skill-misra-c/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/RayenBof97/claude-skill-misra-c/ci.yml?branch=main&style=for-the-badge&label=CI" alt="CI"></a>
  <img src="https://img.shields.io/badge/MISRA%20C-2004%20%7C%202023%20%7C%202025-0b5394?style=for-the-badge" alt="MISRA C editions">
  <img src="https://img.shields.io/badge/Rules-200%20%2B%2021%20directives-1a7f37?style=for-the-badge" alt="Rule count">
  <img src="https://img.shields.io/badge/Claude-Skill-d97757?style=for-the-badge" alt="Claude Skill">
  <img src="https://img.shields.io/badge/CLI-Python%203.11%2B-3776ab?style=for-the-badge&logo=python&logoColor=white" alt="Python CLI">
  <img src="https://img.shields.io/badge/Licence-MIT-555?style=for-the-badge" alt="MIT">
</p>

<p align="center">
  <b>Write, review and fix embedded C against the MISRA C coding standards.</b><br>
  A reference your AI assistant can read, and a command-line tool that checks code.
</p>

---

## Contents

- [What is this?](#what-is-this)
- [What is MISRA C?](#what-is-misra-c)
- [Why a CLI and not just a skill?](#why-a-cli-and-not-just-a-skill)
- [Requirements](#requirements)
- [Install](#install)
- [Quick start](#quick-start)
- [Using the CLI](#using-the-cli)
- [The web UI](#the-web-ui)
- [Using the skill with Claude](#using-the-skill-with-claude)
- [What MISRA-conformant code looks like](#what-misra-conformant-code-looks-like)
- [How it works inside](#how-it-works-inside)
- [Troubleshooting](#troubleshooting)
- [Limits](#limits--read-this-before-using-it-for-a-safety-case)
- [Contributing](#contributing)

---

## What is this?

Two halves of one job, usable together or apart.

| | What it is | Who runs it | Needs |
|---|---|---|---|
| **`misra-c/`** — the skill | A folder of Markdown: every rule for three MISRA editions, a review method, common fixes, a deviation template | Claude, automatically, when your prompt touches MISRA | Claude Code / Claude Desktop |
| **`misra` — the CLI** | A program: rule lookup, violation checking, compliance matrices | You, your CI pipeline, and Claude | Python 3.11+ (cppcheck for checking) |

**A Claude Skill** is a folder of instructions you drop into `~/.claude/skills/`. Claude
reads only its one-line description most of the time, and loads the rest **on demand** —
when the task actually calls for it. So 700 lines of rule tables cost you nothing until
you ask a MISRA question.

**The CLI** is an ordinary Python command-line tool. Nothing about it is AI-specific: it
works in a terminal, in a git hook and in CI exactly the same way.

---

## What is MISRA C?

C lets you write code that compiles cleanly and still behaves unpredictably — signed
overflow, implicit conversions that silently lose bits, `switch` cases falling through,
pointer arithmetic running off an array. In a web server that's a bug. In a brake
controller, an infusion pump or a flight surface it's a hazard.

**MISRA C** is a set of guidelines from The MISRA Consortium that forbids the constructs
most likely to cause those failures. It is the de-facto coding standard for automotive,
medical, industrial and aerospace C, and functional-safety standards (ISO 26262,
IEC 61508, DO-178C) expect you to follow a standard like it.

Guidelines come in two kinds and three categories:

| | Meaning |
|---|---|
| **Rule** | Checkable from the source code, at least in principle |
| **Directive** | Needs documentation, design evidence or review — no tool can prove it |
| **Mandatory** | Never deviate. The code must change |
| **Required** | Deviate only with a formal, approved **deviation record** |
| **Advisory** | Deviate with a lighter record |

And each rule is **Decidable** (a tool can always answer) or **Undecidable** (it cannot,
in general — a human must judge). Those two facts decide whether a finding is "fix it" or
"justify it", which is why this project attaches them to every rule and every finding.

The editions covered here:

| Edition | Guidelines | Use when |
|---|---|---|
| **MISRA C:2004** | 142 rules | Legacy C90 projects |
| **MISRA C:2023** | 200 rules + 21 directives | Current mainstream (C90/C99/C11/C18) |
| **MISRA C:2025** | 201 rules + 22 directives | Newest; adds C23 handling |

> Rule numbers are **not** portable between editions. 2004's Rule 14.4 ("no goto") is not
> 2023's Rule 14.4. Both halves of this project refuse to guess across editions.

---

## Why a CLI and not just a skill?

Because looking a rule up and running a checker are *deterministic* jobs. A language model
doing them is slower, costlier and gives a slightly different answer every time.

Measured on this repository (≈3.7 characters per token):

| Job | Claude reading the tables | Calling the CLI |
|---|---|---|
| Quote one rule | ~7,200 tokens | **~53** |
| Review a C file | ~8,200 tokens *before* the file itself | **0** — findings arrive already labelled |
| Produce a compliance summary | ~10,000 tokens, hand-transcribed | **0** — written straight to disk |

The skill is told to call the CLI when it is installed, and to spend its tokens on the
part that genuinely needs judgment: explaining a finding, writing the fix, drafting a
deviation record.

---

## Requirements

| For | You need |
|---|---|
| The skill | Claude Code or Claude Desktop |
| `misra rule` / `rules` / `matrix` / `rule-texts` | Python 3.11+ *(3.9–3.10 very likely work, untested)* |
| `misra check` | the above **plus** [cppcheck](https://cppcheck.sourceforge.io/) 2.x |

---

## Install

```bash
git clone https://github.com/RayenBof97/claude-skill-misra-c.git
cd claude-skill-misra-c
```

### 1. The skill

```bash
cp -r misra-c ~/.claude/skills/              # every project
# or, for one project only:
mkdir -p <your-project>/.claude/skills && cp -r misra-c <your-project>/.claude/skills/
```

<details>
<summary>Windows / PowerShell</summary>

```powershell
Copy-Item -Recurse misra-c "$env:USERPROFILE\.claude\skills\"
```
</details>

Restart Claude Code, then type `/misra-c` to confirm it loaded.

### 2. The CLI

```bash
pip install git+https://github.com/RayenBof97/claude-skill-misra-c
misra doctor
```

`python -m misra_cli` is equivalent and always works; the short `misra` form needs
Python's scripts directory on your `PATH`.

### 3. cppcheck — only for `misra check`

| | |
|---|---|
| Windows | `winget install Cppcheck.Cppcheck` |
| macOS | `brew install cppcheck` |
| Debian / Ubuntu | `sudo apt install cppcheck` |

`misra doctor` prints what is installed and what is missing:

```console
$ misra doctor
python    3.13.7  (C:\Program Files\Python313\python.exe)
rules     MISRA C:2004: 142 rules, 0 directives
rules     MISRA C:2023: 200 rules, 21 directives
rules     MISRA C:2025: 201 rules, 22 directives
cppcheck  Cppcheck 2.23.0  (C:\Program Files\Cppcheck\cppcheck.exe)

Ready: `misra check <paths>` will run.
```

> **Windows note.** cppcheck's MISRA checking is a Python addon (`addons/misra.py`) and
> the winget package ships the binary without it. If `misra check` says *"Did not find
> addon misra.py"*, fetch the addon for **your** cppcheck version (`cppcheck --version`).
> No administrator rights needed:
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
> Reopen the shell and run `misra doctor`. Per-run alternative:
> `misra check src/ --addon-script path\to\misra.py`.
> `misra rule`, `misra rules` and `misra matrix` need none of this.

---

## Quick start

```bash
misra rule 10.3                       # what does a rule say?
misra rules --grep pointer            # which rules are about pointers?
misra check src/                      # what is wrong with my code?
misra matrix -o gcs.md                # start a guideline compliance summary
```

Then, in Claude:

> *Review `src/can.c` against MISRA C:2023, Mandatory and Required only.*

---

## Using the CLI

| Command | Does | cppcheck |
|---|---|---|
| `misra rule <id>` | One rule or directive: text, category, decidability | no |
| `misra rules` | List and filter the rule set | no |
| `misra check <paths>` | Find violations in C source | **yes** |
| `misra matrix` | Compliance-matrix skeleton (Markdown or CSV) | no |
| `misra rule-texts` | The rule-texts file cppcheck's addon needs | no |
| `misra doctor` | What is installed, and what to install | no |
| `misra gep` | Emit a guideline enforcement plan skeleton | no |
| `misra ui` | Open the local web UI in a browser | for checking |

Every command takes `-e / --edition {2004,2023,2025}` (default **2023**).

### `misra rule` — look one up

Accepts `10.3`, `Rule 10.3`, `Dir 4.12`, even cppcheck's own `misra-c2012-10.3`.

```console
$ misra rule 10.3
Rule 10.3 (Required, Decidable)  [MISRA C:2023]
The value of an expression shall not be assigned to an object with a narrower essential
type or of a different essential type category

$ misra rule "Dir 4.12"
Dir 4.12 (Directive, Assisted)  [MISRA C:2023]
Dynamic memory allocation shall not be used

$ misra rule 5.10 -e 2025
Rule 5.10 (Required, Decidable)  [MISRA C:2025]
A reserved identifier or reserved macro name shall not be declared
(was Rule 21.2 in C:2023)
```

`--json` gives a machine-readable object instead.

### `misra rules` — search the rule set

```console
$ misra rules --category required --grep "essential type"
Rule 10.1 (Required, Decidable)  Operands shall not be of an inappropriate essential type
Rule 10.2 (Required, Decidable)  Expressions of essentially character type shall not be ...
...
8 guideline(s)
```

Filters: `--category mandatory|required|advisory`, `--grep TEXT`,
`--kind rules|directives|all`, `--json`.

### `misra check` — find violations

```console
$ misra check tests/fixtures/violations.c
tests/fixtures/violations.c:6:19  Rule 7.1 (Required, Decidable)
    Octal constants shall not be used
tests/fixtures/violations.c:9:0  Rule 20.7 (Required, Decidable)
    Expressions resulting from the expansion of macro parameters shall be enclosed in parentheses
tests/fixtures/violations.c:17:19  Rule 10.3 (Required, Decidable)
    The value of an expression shall not be assigned to an object with a narrower essential type
tests/fixtures/violations.c:25:9  Rule 15.5 (Advisory, Decidable)
    A function should have a single point of exit at the end
tests/fixtures/violations.c:32:9  Rule 16.3 (Required, Decidable)
    An unconditional break statement shall terminate every switch-clause

10 violation(s): 2 Advisory, 8 Required
```

*(abridged — real output, reproduced by CI on every push)*

Useful flags:

| Flag | Effect |
|---|---|
| `--categories mandatory,required` | Report only those categories |
| `--format json` | Structured output for tooling (and for Claude) |
| `--cppcheck PATH` | Use a specific cppcheck binary |
| `--addon-script PATH` | Use a specific `misra.py` |
| `--cppcheck-arg ARG` | Pass anything else through to cppcheck (repeatable) |

**Exit codes** — this is what makes it usable beyond an interactive terminal:

| Code | Meaning |
|---|---|
| `0` | No violations in the selected categories |
| `1` | Violations found |
| `2` | The run failed (cppcheck missing or broken, bad path, unknown rule) |

A `2` is never dressed up as a clean result. If cppcheck cannot run, you get an error —
not "no violations found". In a safety tool, a false "clean" is the worst possible output.

As a CI gate:

```yaml
- run: misra check src/ --categories mandatory,required
```

As a pre-commit hook:

```bash
#!/bin/sh
git diff --cached --name-only --diff-filter=ACM | grep '\.c$' | xargs -r misra check
```

**Recording a deviation in the code** — cppcheck's inline suppressions are honoured, so a
justified violation stops being reported:

```c
/* Deviation: Rule 11.4 — memory-mapped register, address fixed by the linker script. */
/* cppcheck-suppress misra-c2012-11.4 */
volatile uint32_t *const uart = (volatile uint32_t *)0x40011000U;
```

### Editions and `check`

`misra check` supports `-e 2023` (default) and `-e 2025`. cppcheck's addon implements the
2012-series numbering that both share, and the two rules C:2025 renumbered
(`21.1`→`20.15`, `21.2`→`5.10`) are translated for you, so findings match the edition you
asked for. C:2004 is available for `rule`, `rules` and `matrix`, but not for `check`.

### `misra matrix` and `misra gep` — the compliance artefacts

A clean tool run is not a compliance claim. **MISRA Compliance:2020** — the free MISRA
document that defines what claiming compliance actually requires — asks for four artefacts,
two of which are a table with one row per guideline. Those two the tool writes for you:

```bash
misra matrix -e 2023 -o gcs.md             # guideline compliance summary, 221 rows
misra gep    -e 2023 -o gep.md             # guideline enforcement plan,   221 rows
misra matrix -e 2025 --format csv -o gcs.csv
```

| Artefact | Records | Tool |
|---|---|---|
| **Guideline enforcement plan** (GEP) | how each guideline is checked — compiler, analysis tool, or a named manual review procedure | `misra gep` |
| **Guideline re-categorization plan** (GRP) | any guideline the project moves to a stricter category | yours to write |
| **Deviation records** | each violation of a Required guideline, with justification, risk and sign-off | `misra rule` + the skill's template |
| **Guideline compliance summary** (GCS) | the level of compliance claimed for every guideline, at the end of the project | `misra matrix` |

The GCS is not free text. The level a guideline may claim depends on its MISRA category:

| MISRA Category | Compliance levels that may be claimed |
|---|---|
| Mandatory | Compliant |
| Required | Compliant, Deviations |
| Advisory | Compliant, Deviations, Violations, Disapplied |

*Compliant* — no violations. *Deviations* — violations, all covered by deviation records.
*Violations* — violations not covered. *Disapplied* — compliance was never checked.
A Mandatory guideline can only ever be Compliant, which is why the tool refuses to treat
a Mandatory finding as deviable.

> **One honest gap:** directive rows come out with an empty category. The public tool-vendor
> tables this database is built from record a directive's tool support but not its MISRA
> category, and guessing it would put a wrong value into a compliance document. Fill those
> 21 cells in from your copy of the MISRA guidelines.

---

## The web UI

Prefer clicking to typing? One command, no extra install:

```bash
misra ui
```

It opens a page in your browser with the whole rule set searchable, a checker you can point
at a folder, and the compliance matrix as a download.

![Browsing the rules](docs/ui-rules.jpg)

Search any of the three editions at once by text, category or kind — 31 of the 221 C:2023
guidelines mention pointers.

![Checking a file](docs/ui-check.jpg)

Type a path, pick which categories you care about, and get the same findings the CLI gives,
counted by severity.

**It is local and private.** The server binds to `127.0.0.1` only and the URL carries a
random one-run token, so a page you happen to have open in another tab cannot drive it.
Nothing leaves your machine, and it works offline — no CDN, no fonts, no telemetry.
`--port` pins the port, `--no-browser` just prints the URL.

---

## Using the skill with Claude

Claude loads the skill **on demand** — when you mention MISRA, a rule number, ISO 26262 /
IEC 61508 / DO-178C, or ask whether some C is compliant. Force it with `/misra-c`.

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

Things to ask it:

| You want | Say |
|---|---|
| A review | *Review `drivers/can.c` against MISRA C:2023, Mandatory and Required only.* |
| An explanation | *What does Rule 10.3 say, and why does it exist?* |
| New code | *Write a lock-free ring buffer for a Cortex-M4, MISRA C:2025 compliant.* |
| A migration | *This file was written for MISRA C:2004. What breaks under C:2023?* |
| A deviation record | *I need an integer-to-pointer cast at `mmio.c:88`. Write the deviation record.* |
| A fix | *Fix every Required violation in this file and show me the diff.* |

To apply it to every C file in a project without asking each time, add one line to that
project's `CLAUDE.md`:

```markdown
All C in this repo must be MISRA C:2023 compliant — use the misra-c skill.
```

What the skill will *not* do: tell you the code is compliant. It separates what the tool
proved from what still needs your judgment, and says which is which.

---

## What MISRA-conformant code looks like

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
<tr><td>Rules 14.4, 15.6, 10.6, 20.7, 10.4, 7.2 violated</td><td>Boolean condition, braced body, explicit conversions</td></tr>
</table>

Plus, by default: fixed-width `<stdint.h>` types (Dir 4.6), no dynamic allocation
(Dir 4.12 / Rule 21.3), no `<stdio.h>` or `<stdlib.h>` process calls (Rules 21.6–21.12),
every `switch` with a `default` and terminated clauses (Rules 16.1–16.7), `static` on
everything file-local (Rules 8.7–8.8).

More patterns, each with a before/after fix, are in
[`misra-c/references/common-violations.md`](misra-c/references/common-violations.md).

---

## How it works inside

```
misra-c/                                # the skill
├── SKILL.md                            # method, defaults, deviation template
└── references/
    ├── misra-c-2023-rules.md           # 200 rules + 21 directives   <- source of truth
    ├── misra-c-2025-delta.md           # changes 2023 -> 2025        <- source of truth
    ├── misra-c-2004-rules.md           # 142 legacy rules            <- source of truth
    └── common-violations.md            # the patterns behind most findings
src/misra_cli/                          # the CLI
├── rules.py                            # load and query the rule database
├── check.py                            # cppcheck discovery, invocation, parsing
├── report.py                           # matrix and rule-texts emitters
├── __main__.py                         # argparse, exit codes
└── data/rules.json                     # GENERATED from the Markdown above
scripts/build_rules.py                  # the generator
tests/                                  # pytest, incl. a fixture of planted violations
```

Three design decisions worth knowing:

**One source of truth.** `rules.json` is generated from the skill's own Markdown tables,
and the C:2025 set is generated by applying the delta to the C:2023 table — so the 2023→2025
changes are written down exactly once. CI regenerates the JSON and fails on any diff, so
the tool and the documentation cannot drift apart. After editing a table:

```bash
python scripts/build_rules.py
```

The generator asserts the expected counts (142 / 200+21 / 201+22), so a parsing slip fails
the build instead of silently shipping a rule set with holes in it.

**The CLI does not parse C.** cppcheck does, and does it better than a from-scratch parser
would. What this adds is the join: every finding gets its category and decidability from
the database, filtered how you asked, in the numbering of the edition you asked for.

**Findings are data.** `--format json` exists so Claude, a dashboard or a CI script can
consume the same output a human reads.

---

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `misra: command not found` | Python's scripts directory is not on `PATH`. Use `python -m misra_cli` instead |
| `cppcheck is not installed or not on PATH` | Install it (see above), or pass `--cppcheck /path/to/cppcheck` |
| `Did not find addon misra.py` | Your cppcheck package ships without the Python addons — see the Windows note above |
| `Your Cppcheck installation is broken` | An incomplete install; reinstall cppcheck. The tool exits `2` rather than reporting a clean file |
| `misra check` finds nothing in obviously bad code | cppcheck needs to resolve your includes. Try `--cppcheck-arg -I --cppcheck-arg include/` |
| `cppcheck's addon implements the 2012-series numbering` | `check` does not support `-e 2004`. Use `-e 2023` or `-e 2025` |
| Claude reads the tables instead of running the CLI | It checks once per session — confirm with `misra doctor`, and that the skill is the current version |
| CI fails with *"rules.json is stale"* | You edited a Markdown table; run `python scripts/build_rules.py` and commit the result |

---

## Limits — read this before using it for a safety case

- **Neither half is a certified static analyser.** A compliance claim needs a qualified
  tool with tool-qualification evidence: Perforce QAC, LDRA, Polyspace, PC-lint Plus,
  Parasoft C/C++test.
- **cppcheck's MISRA addon covers roughly the decidable subset** of the guidelines.
  `misra check` reports what it can prove and never prints "compliant". Undecidable rules
  and every directive still need human review.
- **Rule texts are paraphrases** taken from publicly published tool enforcement tables,
  not from the MISRA documents. The official PDFs carry the Amplification, Rationale and
  Exception text for every rule, and formal work needs them:
  [misra.org.uk](https://www.misra.org.uk/).
- **No logo is reproduced here.** "MISRA", "MISRA C" and "MISRA C++" are registered
  trademarks of The MISRA Consortium Limited. This is an unofficial, independent project
  with no affiliation to, or endorsement from, MISRA.

---

## Contributing

Corrections to rule text, category or decidability are very welcome — open an issue with
the edition, the rule number and the official wording.

To change the rule data: edit the Markdown table under `misra-c/references/`, run
`python scripts/build_rules.py`, and commit both the table and the regenerated
`rules.json`. CI enforces that the two agree.

```bash
pip install -e ".[dev]"
pytest -q
```

## Licence

[MIT](LICENSE) — the skill files and the CLI in this repository.
The MISRA guidelines themselves are **not** covered by it.
