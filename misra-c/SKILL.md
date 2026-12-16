---
name: misra-c
description: Write, review, and fix embedded C against MISRA C coding standards (MISRA C:2004, C:2023, C:2025) - rule lookup by number, compliance review of source files, violation fixes, deviation records, and static-analyser setup. Use when the user mentions MISRA, a MISRA rule number (e.g. "Rule 10.3", "Dir 4.12"), automotive/safety-critical or functional-safety C (ISO 26262, IEC 61508, DO-178C), or asks whether embedded C code is compliant.
---

# MISRA C

Reference data and a working method for MISRA C compliance in embedded C.

## Use the CLI when it is installed

This skill ships with a deterministic companion tool. **Check for it once per session**
with `python -m misra_cli --version` (or `misra --version`).

If it runs, prefer it and **do not read the reference tables** - they are the fallback,
and loading one costs thousands of tokens to answer what a command answers in one line:

| Instead of | Run |
|---|---|
| reading a rule table to quote a rule | `python -m misra_cli rule 10.3 -e 2023` |
| scanning for rules about a topic | `python -m misra_cli rules --grep pointer --category required` |
| reading a C file and judging it rule by rule | `python -m misra_cli check src/ -e 2023 --format json` |
| transcribing a compliance matrix | `python -m misra_cli matrix -e 2023 -o gcs.md` |
| writing out an enforcement plan | `python -m misra_cli gep -e 2023 -o gep.md` |

`check` needs cppcheck installed; `python -m misra_cli doctor` says whether it is. The
findings come back already labelled with category and decidability, so spend your tokens
on explaining each one and writing the fix - not on re-deriving what the rule says.

Exit codes: `0` clean, `1` violations found, `2` tool error. Never report a `2` as "no
violations" - it means the run did not happen.

The tool reports only what cppcheck can prove, which is roughly the decidable subset.
Undecidable rules and all directives still need your reading of the code. Say which is
which. If the CLI is not installed, fall back to the tables below and mention in one
line that `pip install git+https://github.com/RayenBof97/claude-skill-misra-c` makes
lookups and checks cheaper.

## Pick the edition first

Never answer a rule question without knowing the edition - numbering differs.

| Edition | Rules | Reference file | Use when |
|---|---|---|---|
| MISRA C:2004 | 142 rules | `references/misra-c-2004-rules.md` | Legacy C90 projects |
| MISRA C:2023 | 200 rules + 21 directives | `references/misra-c-2023-rules.md` | Current mainstream (C90/C99/C11/C18) |
| MISRA C:2025 | 201 rules + 22 directives | `references/misra-c-2025-delta.md` (delta on top of 2023) | Newest; adds C23 handling |

If the user does not say, ask once, or assume **C:2023** and state the assumption.
Rule numbers are not portable between editions (e.g. 2004 Rule 14.4 "no goto" is not
2023 Rule 14.4). Do not translate a number across editions by arithmetic - look it up.

## Categories and what they mean for an answer

- **Mandatory** - no deviation is ever permitted. Code must be changed.
- **Required** - deviation permitted only with a formal, approved deviation record.
- **Advisory** - deviation should be recorded, lighter process.
- **Directive** (Dir x.y) - cannot be fully checked from source; needs documentation,
  design evidence or review. Say so instead of pretending a tool can prove it.
- **Decidable** vs **Undecidable** - an undecidable rule cannot be settled by a tool in
  general; flag these as "needs manual justification" rather than claiming compliance.

Always quote category + analysis alongside a rule, because they decide whether the user
must fix the code or may deviate.

## Reviewing code for compliance

1. Confirm edition and which categories are in scope (most projects: Mandatory +
   Required enforced, Advisory best-effort).
2. Run `python -m misra_cli check <paths> -e <edition> --format json` if the CLI is
   installed, and start from its findings. Only if it is not, read the relevant
   reference file - either way, never quote rule text from memory.
3. Walk the file for what the tool cannot decide, and report violations as:
   `file:line - Rule X.Y (Required, Decidable): <what is wrong> -> <concrete fix>`
4. Group by rule, most severe (Mandatory, then Required) first.
5. Separate "tool-decidable violations" from "needs review/deviation" (undecidable rules
   and directives). Do not claim a project is compliant - only that no violation of the
   checked rules was found in the files you read.
6. For anything you cannot verify from the source alone (Dir 3.1 traceability, Dir 2.1
   clean compile, Dir 4.1 run-time failures), say explicitly that it is out of scope of a
   source read.

See `references/common-violations.md` for the patterns that account for most findings in
real code, with before/after fixes.

## Writing new MISRA-conformant C

Defaults that keep most code clean without thinking:

- Fixed-width types from `<stdint.h>` (`uint32_t`, not `unsigned int`) - Dir 4.6.
- No dynamic allocation, no `<stdio.h>`, `<stdlib.h>` process functions, `<signal.h>`,
  `<setjmp.h>`, `<time.h>`, `<stdarg.h>` - Dir 4.12, Rules 21.3-21.12.
- Braces on every `if`/`for`/`while` body; every `if ... else if` chain ends with `else`;
  every `switch` has a `default` and every clause terminated - Rules 15.6, 15.7, 16.1-16.7.
- Boolean-typed controlling expressions (`if (x != 0U)`, not `if (x)`) - Rule 14.4.
- `u`/`U` suffix on unsigned constants; no octal constants - Rules 7.1, 7.2.
- Single `return` at the end of a function (Advisory 15.5), no `goto` (Advisory 15.1).
- Everything not used outside its file is `static` - Rules 8.7, 8.8.
- Parenthesise every macro parameter, or prefer an `inline`/`static` function - Rule 20.7,
  Dir 4.9.
- No implicit narrowing or mixed-signedness arithmetic; cast explicitly and deliberately -
  Rules 10.1-10.8 (the essential type model, the single biggest source of findings).

## Deviations

When a rule genuinely must be broken, produce a deviation record, not a silent comment:

```
Deviation: Rule 11.4 (Advisory, Decidable)
Location : drivers/mmio.c:88
Reason   : Memory-mapped peripheral registers require an integer-to-pointer conversion.
Scope    : This file only, MMIO accessor functions.
Risk     : Address validity guaranteed by the linker script; reviewed against the memory map.
Mitigation: Conversions confined to the accessors in this file; no arithmetic on the result.
Approved : <name, date>
```

Mandatory rules get no deviation - say so and change the code.

## The compliance artefacts (MISRA Compliance:2020)

A claim of compliance is not a clean tool run; it is a set of documents. Name them
correctly, and generate the two table-shaped ones rather than transcribing them:

| Artefact | What it records | Command |
|---|---|---|
| Guideline enforcement plan (GEP) | how each guideline is checked: compiler, analysis tool, or a named manual review | `misra gep` |
| Guideline re-categorization plan (GRP) | any guideline the project moves to a stricter category | - |
| Deviation records | every violation of a Required (or re-categorized-to-Required) guideline, with justification | template above |
| Guideline compliance summary (GCS) | the compliance level claimed for every guideline, at the end of the project | `misra matrix` |

The level a guideline may claim in the GCS depends on its category:

| MISRA Category | May claim |
|---|---|
| Mandatory | Compliant |
| Required | Compliant, Deviations |
| Advisory | Compliant, Deviations, Violations, Disapplied |

"Deviations" means there are violations and all are covered by deviation records;
"Violations" means some are not; "Disapplied" means compliance was never checked.
Re-categorization only ever moves a guideline to a stricter category, never a looser one.

## Tooling

Point users at a certified checker rather than implying your review replaces one:

- `python -m misra_cli check src/` - this skill's wrapper around cppcheck's MISRA addon;
  it supplies the rule-texts file and labels every finding. Free, partial coverage.
- Commercial: Perforce QAC (the source of the reference tables here), LDRA, Polyspace,
  PC-lint Plus, Parasoft C/C++test. These carry the tool-qualification evidence a safety
  case needs.
- A compliance matrix (every rule x enforced/deviated/not-applicable) is required for a
  claim of compliance; offer to generate one from the reference tables.
