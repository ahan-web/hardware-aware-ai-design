#ifdef NDEBUG
#error "Tests require assertions enabled"
#endif
#include "quality.h"
#include <assert.h>
#include <math.h>

int main(void)
{
    Bundle active = {1,1,1}, next = {2,2,2};
    Metrics r[2];
    Arm a = baseline, b = proposal;
    assert(attempt(&active, next, &a, &b, 1, r) == REJECT);
    assert(fabs(r[0].ap - 23.0/36) < 1e-12 && r[1].ap == 1);
    assert(!r[0].fn && r[0].fp == 1 && r[1].fn == 1 && !r[1].fp);
    assert((r[0].hits & ~r[1].hits) == 4 && r[1].budget_hits == 7);
    --b.count;
    assert(attempt(&active, next, &a, &b, 1, r) == PENDING);
    b = proposal;
    b.rank[2].truth = 1;
    assert(attempt(&active, next, &a, &b, 1, r) == INVALID);
    b = proposal;
    --a.count;
    b.rank[2].truth = 1;
    assert(attempt(&active, next, &a, &b, 1, r) == INVALID);
    assert(attempt(&active, next, &b, &a, 1, r) == INVALID);
    a = baseline;
    b = proposal;
    b.whole_ties = 0;
    assert(attempt(&active, next, &a, &b, 1, r) == INVALID);

    a.rank[3].score = 69;
    b = proposal;
    b.rank[2] = (Entry){80,0};
    b.rank[3].score = 75;
    assert(attempt(&active, next, &a, &b, 1, r) == REJECT);
    assert(r[0].fn == r[1].fn && r[1].fp == 2);

    a = baseline;
    b = proposal;
    b.rank[2].score = b.rank[3].score = 70;
    assert(attempt(&active, (Bundle){2,2,1}, &a, &b, 0, r) == INVALID);
    assert(active.model == 1 && active.preprocess == 1 && active.output == 1);
    assert(attempt(&active, next, &a, &b, 0, r) == REVIEW);
    assert(!r[0].budget_hits && r[1].budget_hits == 3 && r[1].hits == 7);
    assert(fabs(r[1].ap - 11.0/12) < 1e-12);
    assert(active.model == 2 && active.preprocess == 2 && active.output == 2);
    return 0;
}
