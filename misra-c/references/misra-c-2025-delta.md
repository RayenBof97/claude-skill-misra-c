# MISRA C:2025 — differences from MISRA C:2023

MISRA C:2025 (First Edition) has 223 guidelines = **201 rules + 22 directives** (C:2023: 200 rules + 21 directives).
The overwhelming majority of rules are textually identical to C:2023 — use
`misra-c-2023-rules.md` as the base list and apply the changes below.

## Rules removed / renumbered

| C:2023 | C:2025 | Change |
|---|---|---|
| Rule 1.2 "Language extensions should not be used" | — | Removed as a rule; replaced by **Dir 1.2** "The use of language extensions should be minimised" |
| Rule 11.7 "A cast shall not be performed between pointer to object and a non-integer arithmetic type" | — | Removed (absorbed by the reworded 11.4 / 11.6) |
| Rule 17.6 "The declaration of an array parameter shall not contain the static keyword between the [ ]" | — | Removed |
| Rule 21.1 | **Rule 20.15** | "#define and #undef shall not be used on a reserved identifier or reserved macro name" moved into the preprocessing section |
| Rule 21.2 | **Rule 5.10** | "A reserved identifier or reserved macro name shall not be declared" moved into the identifiers section |

## Rules added

| Id | Description | Category | Analysis |
|---|---|---|---|
| 8.18 | There shall be no tentative definitions in a header file | Required | Decidable |
| 8.19 | There should be no external declarations in a source file | Advisory | Decidable |
| 11.11 | Pointers shall not be implicitly compared to NULL | Required | Decidable |
| 19.3 | A union member shall not be read unless it has been previously set | Required | Undecidable |

## Rules reworded

| Id | C:2025 text | Note |
|---|---|---|
| 11.4 | A conversion shall not be performed between a pointer to object and an arithmetic type | Was "should not ... and an integer type"; still listed as Advisory |
| 11.8 | A conversion shall not remove any const, volatile or _Atomic qualification from the type pointed to by a pointer | "cast" → "conversion"; _Atomic added |
| 16.3 | Every switch-clause shall be appropriately terminated | Was "An unconditional break statement shall terminate every switch-clause"; now allows other terminations (e.g. return, noreturn) |
| 20.7 | Expressions resulting from the expansion of macro parameters shall be appropriately delimited | Was "shall be enclosed in parentheses" |

## Directives

| Id | Change |
|---|---|
| Dir 1.2 | **New**: "The use of language extensions should be minimised" (Assisted) — replaces Rule 1.2 |
| Dir 4.6 | Reworded: "... in place of basic integer types" (was "basic numerical types") |

Everything else (Dir 1.1, 2.1, 3.1, 4.1–4.15, 5.1–5.3) is unchanged.
