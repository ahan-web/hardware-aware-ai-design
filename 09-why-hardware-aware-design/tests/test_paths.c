#include "paths.h"
#include <assert.h>
#include <math.h>
#include <string.h>

int main(void)
{
    Trial t = trial;
    Result r;
    t.frames[1].direct[3] = 0;
    assert(evaluate(&t, STEADY, STRIDE, &r) == REVIEW);
    assert(r.fps[0] == 35 && r.fps[1] == 38 && r.p95_ms[0] == 52 && r.p95_ms[1] == 48);
    assert(evaluate(&t, SPARSE, STRIDE, &r) == KEEP);
    assert(r.p95_ms[0] == 40 && r.p95_ms[1] == 48);
    assert(evaluate(&t, STEADY, 3, &r) == INVALID && r.bad_frame == 0 && r.bad_row == 1);
    assert(evaluate(&t, STEADY, SIZE_MAX, &r) == INVALID);
    assert(evaluate(&t, STEADY, 2, &r) == INVALID);
    t.frames[1].direct[12]++;
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID && r.bad_frame == 1 && r.bad_row == 2);
    memset(t.frames[0].direct, 0, sizeof t.frames[0].direct);
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID && r.bad_row == 0 && r.fps[0] == 0);
    t.frames[0].direct_size--;
    assert(evaluate(&t, STEADY, STRIDE, &r) == PENDING);

    t = trial;
    for (int i = 0; i < RUNS; ++i)
        if (t.runs[i].load == STEADY && t.runs[i].path == DIRECT)
            for (int j = 0; j < SAMPLES; ++j) t.runs[i].latency_ms[j] = 1;
    assert(evaluate(&t, STEADY, STRIDE, &r) == REVIEW && r.p95_ms[1] == 1);
    t.frames[0].direct[STRIDE] ^= 1;
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID && r.bad_row == 1);
    t.count = 0;
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID && r.bad_row == 1);

    t = trial;
    for (int i = 8; i < RUNS; ++i)
        for (int j = 0; j < SAMPLES; ++j) t.runs[i].latency_ms[j] = 44;
    assert(evaluate(&t, SPARSE, STRIDE, &r) == REVIEW && r.p95_ms[0] == 44);
    for (int i = 0; i < 4; ++i) t.runs[i].completions = 140;
    assert(evaluate(&t, STEADY, STRIDE, &r) == KEEP);
    t = trial;
    t.count--;
    assert(evaluate(&t, SPARSE, STRIDE, &r) == PENDING);
    assert(evaluate(&t, STEADY, STRIDE, &r) == REVIEW);
    t.runs[0].order = 2;
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID);
    t = trial;
    t.runs[5].latency_ms[0] = NAN;
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID);
    t = trial;
    t.runs[5].count = SAMPLES - 1;
    assert(evaluate(&t, STEADY, STRIDE, &r) == PENDING);
    t.runs[5].count = SAMPLES + 1;
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID);
    t.runs[5] = t.runs[4];
    assert(evaluate(&t, STEADY, STRIDE, &r) == INVALID);
    return 0;
}
