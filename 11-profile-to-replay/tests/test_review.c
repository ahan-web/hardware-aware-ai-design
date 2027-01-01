#include "review.h"
#include <assert.h>

typedef struct { char axis; int32_t inputs, outputs, ticks; } Point;

static bool input_delta(Point a, Point b, int64_t *delta)
{
    if (a.axis != 'i' || b.axis != 'i' || a.outputs != b.outputs ||
        a.outputs <= 0 || a.inputs <= 0 || a.inputs >= b.inputs ||
        a.ticks <= 0 || b.ticks <= 0) return false;
    *delta = (int64_t)b.ticks - a.ticks;
    return true;
}

int main(void)
{
    Point a = {'i',19,16,7}, b = {'i',20,16,10}, c = {'i',21,16,8};
    int64_t delta;
    assert(input_delta(a, b, &delta) && delta == 3);
    assert(input_delta(b, c, &delta) && delta == -2);
    assert(!input_delta(a, (Point){'o',16,20,10}, &delta));
    assert(!input_delta(a, (Point){'i',20,17,10}, &delta));
    assert(input_delta(a, (Point){'i',38,16,7}, &delta) && delta == 0);

    Report r;
    Replay p = example;
    assert(review(&p, &r) == REVIEW);
    for (int i = 0; i < LOADS; ++i) {
        assert(r.pair[i][AB].saved == 3);
        assert(r.pair[i][BA].saved == 2);
    }
    p.profile[PREPARE] = 8;
    assert(review(&p, &r) == REVIEW);
    p.target = SELECT;
    assert(review(&p, &r) == INVALID);
    p = example;
    p.pairs[3].b[1].ticks = 15;
    assert(review(&p, &r) == REJECT && r.pair[BURST][BA].shortfall);
    assert(r.pair[BURST][BA].faults[1] == DEADLINE);
    p.pairs[3].b[0].ticks = 10;
    assert(review(&p, &r) == REJECT && !r.pair[BURST][BA].shortfall);
    p = example;
    p.count--;
    assert(review(&p, &r) == PENDING && !r.pair[BURST][BA].present);
    p.pairs[0].b[0].result++;
    assert(review(&p, &r) == REJECT && r.pair[EVEN][AB].faults[0] == OUTPUT);
    p.pairs[0].a[0].result++;
    assert(review(&p, &r) == INVALID);
    p = example;
    p.pairs[0].a[0] = example.pairs[0].a[1];
    p.pairs[0].a[1] = example.pairs[0].a[0];
    assert(review(&p, &r) == INVALID);
    p = example;
    p.pairs[1] = p.pairs[0];
    assert(review(&p, &r) == INVALID);
    p = example;
    p.pairs[0].b[0].ticks = 0;
    assert(review(&p, &r) == INVALID);
    p.pairs[0].b[0].ticks = p.pairs[0].b[1].ticks = INT32_MAX;
    assert(review(&p, &r) == REJECT);
    assert(r.pair[EVEN][AB].saved == 25 - INT64_C(2) * INT32_MAX);
    return 0;
}
