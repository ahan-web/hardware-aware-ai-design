#include "ablation.h"
#include <assert.h>

/* One score row per query. Only the K and V columns are grouped. */
static int32_t score_count(uint8_t rows, uint8_t width, int key_count, int value_count)
{
    if (!rows || !width || width % 3 ||
        key_count != value_count || key_count != (int32_t)rows * width / 3) return -1;
    return (int32_t)rows * width * key_count;
}

int main(void)
{
    assert(score_count(3, 6, 6, 6) == 108);
    assert(score_count(3, 6, 6, 5) == -1);
    assert(score_count(3, 5, 5, 5) == -1);
    Comparison c;
    assert(compare(&anchor, &control, &narrow, &c) == ELIGIBLE);
    assert(c.ap_loss == 1 && c.small_loss == 2);
    assert(c.control[SLOW].mean_ms == 71 && c.candidate[SLOW].mean_ms == 62);
    assert(c.control[BUSY].mean_ms == 80 && c.candidate[BUSY].mean_ms == 71);
    assert(compare(&anchor, &control, &omit, &c) == REJECT);
    assert(c.ap_loss == 6 && c.small_loss == 11 && !c.failures[BUSY]);
    assert(compare(&anchor, &control, &local, &c) == PENDING);
    assert(compare(&anchor, &control, &partial, &c) == PENDING);
    assert(compare(&anchor, &control, &early, &c) == INVALID);

    Arm a = narrow;
    for (int i = 0; i < 4; ++i) {
        Run *r = &a.rows[i];
        r->ap = 610;
        r->small = 430;
        r->p95_ms = r->load == SLOW ? 680 : 770;
        r->unique_mib = 480;
        r->context_mib = 120;
    }
    assert(compare(&anchor, &control, &a, &c) == ELIGIBLE);
    a.rows[0].context_mib++;
    a.rows[0].fps--;
    a.rows[0].p95_ms++;
    assert(compare(&anchor, &control, &a, &c) == REJECT);
    assert(c.failures[SLOW] == (CONTEXT | RATE | LATENCY) && !c.failures[BUSY]);
    a.rows[0].ap++;
    assert(compare(&anchor, &control, &a, &c) == INVALID);
    a = control;
    a.rows[0].differences++;
    assert(compare(&anchor, &a, &narrow, &c) == INVALID);
    a = anchor;
    a.rows[0] = a.rows[1];
    assert(compare(&a, &control, &narrow, &c) == INVALID);
    a = narrow;
    a.rows[0].initial = BASE;
    assert(compare(&anchor, &control, &a, &c) == INVALID);
    a = narrow;
    a.rows[0].repeat = 0;
    assert(compare(&anchor, &control, &a, &c) == INVALID);
    assert(compare(&anchor, &narrow, &omit, &c) == INVALID);
    return 0;
}
