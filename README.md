# MISRA C — Claude Skill

<p align="center">
  <img src="https://img.shields.io/badge/MISRA%20C-2004%20%7C%202023%20%7C%202025-0b5394?style=for-the-badge" alt="MISRA C editions">
  <img src="https://img.shields.io/badge/Rules-200%20%2B%2021%20directives-1a7f37?style=for-the-badge" alt="Rule count">
  <img src="https://img.shields.io/badge/Claude-Skill-d97757?style=for-the-badge" alt="Claude Skill">
  <img src="https://img.shields.io/badge/Domain-Embedded%20C-555?style=for-the-badge&logo=c&logoColor=white" alt="Embedded C">
</p>

<p align="center">
  <b>Teach Claude to write, review and fix embedded C against the MISRA C coding standards.</b><br>
  Rule lookup by number · compliance review of real source files · concrete fixes · deviation records.
</p>

---

## What this is

A [Claude Skill](https://docs.claude.com/en/docs/claude-code/skills) — a folder of Markdown that
Claude loads **on demand** when a task touches MISRA C. The rule tables stay out of the context
window until they are actually needed, so the skill costs nothing when you are not doing
safety-critical C.

| Edition | Guidelines | File |
|---|---|---|
| ![2004](https://img.shields.io/badge/MISRA%20C-2004-7f7f7f) | 142 rules (C90, legacy) | `misra-c/references/misra-c-2004-rules.md` |
| ![2023](https://img.shields.io/badge/MISRA%20C-2023-0b5394) | 200 rules + 21 directives | `misra-c/references/misra-c-2023-rules.md` |
| ![2025](https://img.shields.io/badge/MISRA%20C-2025-1a7f37) | 201 rules + 22 directives | `misra-c/references/misra-c-2025-delta.md` |

Every rule carries its **category** (Mandatory / Required / Advisory) and its **decidability**
(Decidable / Undecidable) — the two facts that decide whether you must change the code or may
raise a deviation.

---

## Installation

### Option A — all your projects (recommended)

```bash
git clone https://github.com/RayenBof97/claude-skill-misra-c.git
cp -r claude-skill-misra-c/misra-c ~/.claude/skills/
```

<details>
<summary>Windows / PowerShell</summary>

```powershell
git clone https://github.com/RayenBof97/claude-skill-misra-c.git
Copy-Item -Recurse claude-skill-misra-c\misra-c "$env:USERPROFILE\.claude\skills\"
```
</details>

### Option B — one project only

```bash
mkdir -p .claude/skills
cp -r /path/to/claude-skill-misra-c/misra-c .claude/skills/
```

Restart Claude Code. Confirm it loaded with `/misra-c`.

---

## How Claude uses it

```mermaid
flowchart TD
    A["You ask something about C"] --> B{"Mentions MISRA, a rule number,<br/>ISO 26262 / IEC 61508 / DO-178C,<br/>or safety-critical C?"}
    B -- no --> Z["Normal Claude. Skill stays unloaded."]
    B -- yes --> C["Loads SKILL.md"]
    C --> D{"Which edition?"}
    D -->|2004| E["references/misra-c-2004-rules.md"]
    D -->|2023| F["references/misra-c-2023-rules.md"]
    D -->|2025| G["2023 table + misra-c-2025-delta.md"]
    E & F & G --> H["Reads your code"]
    H --> I["file:line — Rule X.Y (Required, Decidable)<br/>what is wrong → concrete fix"]
    I --> J{"Rule is Undecidable<br/>or a Directive?"}
    J -- yes --> K["Flagged: needs manual review<br/>or a deviation record"]
    J -- no --> L["Fix applied or proposed"]
```

The skill fires on its own when your prompt matches. You can also force it with `/misra-c`.

---

## Usage

**Look a rule up**

> *What does MISRA C:2023 Rule 10.3 say, and is it Required?*

**Review a file**

> *Review `drivers/can.c` against MISRA C:2023, Mandatory and Required only.*

```
drivers/can.c:42  Rule 10.4 (Required, Decidable)
  Mixed signedness in `if (idx < count)` — idx is int32_t, count is uint32_t.
  → if ((idx >= 0) && ((uint32_t)idx < count))

drivers/can.c:88  Rule 11.4 (Advisory, Decidable)
  Integer-to-pointer conversion for a memory-mapped register.
  → Unavoidable for MMIO. Raise a deviation; confine the cast to this accessor.
```

**Write new code**

> *Write a lock-free ring buffer for a Cortex-M4, MISRA C:2025 compliant.*

**Port between editions**

> *This file was written for MISRA C:2004. What breaks under C:2023?*

**Produce a deviation record**

> *I need an integer-to-pointer cast at `mmio.c:88`. Write me the deviation record.*

---

## What it changes in the generated code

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
<tr><td>Rule 14.4, 15.6 violated</td><td>Boolean condition, braced body</td></tr>
</table>

Plus, by default: fixed-width `<stdint.h>` types (Dir 4.6), no dynamic allocation
(Dir 4.12 / Rule 21.3), no `<stdio.h>` / `<stdlib.h>` process calls (Rules 21.6–21.12),
`switch` with `default` and terminated clauses (Rules 16.1–16.7), `static` on everything
file-local (Rules 8.7–8.8).

---

## Make it apply to every C file in a project

The skill needs a trigger. If you want it on for all C work in a repo, add one line to that
repo's `CLAUDE.md`:

```markdown
All C in this repo must be MISRA C:2023 compliant — use the misra-c skill.
```

---

## Repository layout

```
misra-c/
├── SKILL.md                            # Trigger description, method, defaults, deviation template
└── references/
    ├── misra-c-2023-rules.md           # 200 rules + 21 directives, full table
    ├── misra-c-2025-delta.md           # Changes from 2023 → 2025 (added/removed/renumbered/reworded)
    ├── misra-c-2004-rules.md           # 142 legacy rules
    └── common-violations.md            # The patterns behind most findings, with before/after C
```

2025 is stored as a **delta** on 2023 rather than a second full table: the editions are ~98%
identical, and one table to maintain beats two that drift apart.

---

## Limits — read this before using it for a safety case

- **This is not a certified static analyser.** It is a careful reviewer. A compliance claim needs
  a qualified tool: Perforce QAC, LDRA, Polyspace, PC-lint Plus, Parasoft C/C++test — or
  `cppcheck --addon=misra` for partial free coverage.
- **Rule texts are paraphrases** from publicly published tool enforcement tables, not the MISRA
  documents. The official PDFs carry the Amplification, Rationale and Exception text for every
  rule, and you need them for formal work. Buy them at
  [misra.org.uk](https://www.misra.org.uk/).
- **Undecidable rules and all Directives cannot be settled from source alone.** The skill is
  instructed to say so rather than claim compliance.
- **No logo is reproduced here.** "MISRA", "MISRA C" and "MISRA C++" are registered trademarks of
  The MISRA Consortium Limited. This is an unofficial, independent project with no affiliation to
  or endorsement from MISRA.

---

## Licence

[MIT](LICENSE) — the skill files in this repository.

The MISRA guidelines themselves are **not** covered by it: "MISRA", "MISRA C" and "MISRA C++" are
registered trademarks of The MISRA Consortium Limited, and the official documents are copyright
MISRA. This project is unofficial and unaffiliated.

---

## Contributing

Corrections to rule text, category or decidability are very welcome — open an issue with the
edition, the rule number and the official wording.
