# Common MISRA C violations and their fixes

Rule numbers are MISRA C:2023 (same numbers in C:2025 except where noted).

## Essential type model (Rules 10.1-10.8) - the biggest source of findings

```c
/* bad */
uint8_t  a = 200U;
uint8_t  b = 100U;
uint16_t c = a + b;          /* 10.6: composite expression assigned to wider type */

/* good */
uint16_t c = (uint16_t)a + (uint16_t)b;
```

```c
/* bad */
int32_t  i = -1;
uint32_t u = 10U;
if (i < u) { }               /* 10.4: mixed signedness */

/* good */
if (i < 0) { } else if ((uint32_t)i < u) { }
```

```c
/* bad */
uint8_t x = some_uint32;     /* 10.3: narrower essential type */
/* good */
uint8_t x = (uint8_t)(some_uint32 & 0xFFU);
```

## Boolean controlling expressions (Rule 14.4)

```c
/* bad */  if (ptr) { }            if (count) { }
/* good */ if (ptr != NULL) { }    if (count != 0U) { }
```
C:2025 Rule 11.11 additionally forbids implicit comparison of pointers to NULL.

## Control flow (15.6, 15.7, 16.1-16.7)

```c
/* bad */
if (a) foo();
else if (b) bar();

switch (s) {
  case 1: f(); 
  case 2: g(); break;
}

/* good */
if (a != 0U)
{
    foo();
}
else if (b != 0U)
{
    bar();
}
else
{
    /* no action required */
}

switch (s)
{
    case 1U:
        f();
        break;
    case 2U:
        g();
        break;
    default:
        /* no action required */
        break;
}
```
A `switch` needs >= 2 clauses (16.6) and a `default` (16.4) that is first or last (16.5).

## Constants and literals (7.1, 7.2, 7.4)

```c
/* bad */  mask = 010;  n = 100;  char *s = "hi";
/* good */ mask = 8U;   n = 100U; const char *s = "hi";
```

## Macros (20.7, Dir 4.9)

```c
/* bad */  #define SQ(x) x * x
/* good */ #define SQ(x) ((x) * (x))
/* better (Dir 4.9) */ static inline uint32_t sq(uint32_t x) { return x * x; }
```
`#define`/`#undef` on reserved names is Rule 21.1 (C:2025: 20.15); declaring a reserved
identifier is 21.2 (C:2025: 5.10) - this catches leading-underscore names.

## Pointers (11.x, 18.x)

```c
/* bad */  void *p = &obj; Foo *f = p;        /* 11.5 advisory */
/* bad */  Foo *f = (Foo *)0x40000000;        /* 11.4 advisory - needs a deviation */
/* bad */  int arr[n];                        /* 18.8 variable-length array */
/* bad */  p = p + 1;                         /* 18.4 advisory - use arr[i] */
```
Casting away `const`/`volatile` is Rule 11.8, Required - always a real defect.

## Standard library bans

| Banned | Rule | Use instead |
|---|---|---|
| `malloc`/`free`/`calloc`/`realloc` | 21.3, Dir 4.12 | Static pools, fixed buffers |
| `printf`/`scanf`/`fopen` | 21.6 | Project logging/HAL layer |
| `atoi`/`atof`/`atol` | 21.7 | `strtol` with errno handling, or custom parser |
| `abort`/`exit`/`getenv`/`system` | 21.8, 21.21 | Fault handler / reset path |
| `bsearch`/`qsort` | 21.9 | Own implementation |
| `<time.h>` | 21.10 | Tick counter from the HAL |
| `<setjmp.h>`, `<signal.h>`, `<stdarg.h>` | 21.4, 21.5, 17.1 | Error-code returns, fixed-arity APIs |
| `rand`/`srand` | 21.24 | Hardware RNG |

## Declarations and linkage (8.x)

```c
/* bad */  int helper(void) { ... }           /* 8.7/8.8: used in one TU only */
/* good */ static int32_t helper(void) { ... }

/* bad */  void f();                          /* 8.2: not in prototype form */
/* good */ void f(void);
```
C:2025 adds 8.18 (no tentative definitions in headers) and 8.19 (no extern declarations
in .c files - put them in the header).

## Unused and dead code (2.x)

Unused parameters (2.7), unused macros (2.5), unreachable (2.1) and dead (2.2) code are
all violations. Delete it; do not comment it out (Dir 4.4).

## Function returns (17.7, Dir 4.7)

```c
/* bad */  memset(buf, 0, n);     /* 17.7: return value discarded */
/* good */ (void)memset(buf, 0, n);
```
But if the function returns *error information*, Dir 4.7 requires testing it - a `(void)`
cast is not a fix there.
