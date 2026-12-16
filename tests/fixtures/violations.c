/* Deliberate MISRA C violations, used by tests/test_check.py.
 * Each marked rule must be reported by `misra check`. Do not "fix" this file. */
#include <stdint.h>

/* Rule 7.1  - octal constant */
#define MODE_MASK 010

/* Rule 20.7 - macro parameter not parenthesised */
#define SQUARE(x) (x * x)

/* Rule 8.4  - external definition with no visible compatible declaration
 * Rule 8.7  - external linkage although used in one translation unit only */
uint32_t g_counter = 0U;

static uint32_t narrow(uint32_t wide)
{
    uint8_t small = wide;        /* Rule 10.3 - assignment to a narrower type */
    return small;
}

static int32_t flow(int32_t a)
{
    if (a > 0)
    {
        return 1;                /* Rule 15.5 - more than one point of exit */
    }

    switch (a)
    {
        case 0:
            a = 1;               /* Rule 16.3 - clause not terminated by break */
        default:
            break;
    }

    return a;
}

int32_t entry(void)
{
    uint32_t local = narrow(300U);
    local = (uint32_t)SQUARE(2) + (uint32_t)MODE_MASK;
    g_counter = local;
    return flow((int32_t)local);
}
