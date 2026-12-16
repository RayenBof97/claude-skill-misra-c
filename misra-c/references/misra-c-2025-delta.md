# MISRA C:2025 — differences from MISRA C:2023

MISRA C:2025 (First Edition) has 223 guidelines = **201 rules + 22 directives** (C:2023: 200 rules + 21 directives).
The overwhelming majority of rules are textually identical to C:2023 — use
`misra-c-2023-rules.md` as the base list and apply the changes below.

> The tables in this file are machine-read by `scripts/build_rules.py` to generate the C:2025
> rule set from the C:2023 one. Keep the column layouts as they are, and rebuild
> (`python scripts/build_rules.py`) after editing.

## Rules removed

| Id | C:2023 text | Note |
|---|---|---|
| 1.2 | Language extensions should not be used | Replaced by Dir 1.2 "The use of language extensions should be minimised" |
| 11.7 | A cast shall not be performed between pointer to object and a non-integer arithmetic type | Absorbed by the reworded 11.4 / 11.6 |
| 17.6 | The declaration of an array parameter shall not contain the static keyword between the [ ] | Removed |

## Rules renumbered

| C:2023 | C:2025 | Description |
|---|---|---|
| 21.1 | 20.15 | #define and #undef shall not be used on a reserved identifier or reserved macro name |
| 21.2 | 5.10 | A reserved identifier or reserved macro name shall not be declared |

## Rules added

| Id | Description | Category | Analysis |
|---|---|---|---|
| 8.18 | There shall be no tentative definitions in a header file | Required | Decidable |
| 8.19 | There should be no external declarations in a source file | Advisory | Decidable |
| 11.11 | Pointers shall not be implicitly compared to NULL | Required | Decidable |
| 19.3 | A union member shall not be read unless it has been previously set | Required | Undecidable |

## Rules reworded

| Id | C:2025 text | Category | Analysis | Note |
|---|---|---|---|---|
| 11.4 | A conversion shall not be performed between a pointer to object and an arithmetic type | Advisory | Decidable | Was "should not ... and an integer type"; still listed as Advisory |
| 11.8 | A conversion shall not remove any const, volatile or _Atomic qualification from the type pointed to by a pointer | Required | Decidable | "cast" became "conversion"; _Atomic added |
| 16.3 | Every switch-clause shall be appropriately terminated | Required | Decidable | Was "An unconditional break statement shall terminate every switch-clause"; now allows return and other terminations |
| 20.7 | Expressions resulting from the expansion of macro parameters shall be appropriately delimited | Required | Decidable | Was "shall be enclosed in parentheses" |

## Directives added

| Id | Description | Tool support | Note |
|---|---|---|---|
| Dir 1.2 | The use of language extensions should be minimised | Assisted | Replaces Rule 1.2 |

## Directives reworded

| Id | C:2025 text | Tool support | Note |
|---|---|---|---|
| Dir 4.6 | typedefs that indicate size and signedness should be used in place of basic integer types | Assisted | Was "basic numerical types" |

Everything else (Dir 1.1, 2.1, 3.1, 4.1–4.5, 4.7–4.15, 5.1–5.3) is unchanged from C:2023.
