#include "parity.h"
#include <assert.h>
#include <math.h>

int main(void)
{
    Graph g = saved;
    Comparison r = compare(&saved,&g,1e-6);
    assert(!r.failures && !r.score_error && !r.raw_error && !r.box_error);
    assert(r.ref.box[1][0] == 1.5 && r.ref.box[1][1] == 1);
    Selection s = r.ref.operating;
    assert(s.count == 2 && s.index[0] == 2 && s.cls[0] == 1);
    assert(s.index[1] == 1 && s.cls[1] == 0);
    g.regroup = true;
    r = compare(&saved,&g,1e-6);
    assert(r.failures == (RANK|NMS|OPERATING) && r.score_error == 0x1p-23);
    assert(r.candidate.operating.index[1] == 0);
    assert(!(compare(&saved,&g,0x1p-23).failures & SCORE));
    assert(compare(&saved,&g,0x1p-24).failures & SCORE);
    g = saved;
    g.silu = true;
    assert(!compare(&g,&g,1e-6).failures);
    r = compare(&saved,&g,1e-6);
    assert(r.failures == (ACTIVATION|SCORE|OPERATING));
    assert(fabs(r.score_error-.260145485) < 1e-9 && !r.candidate.operating.count);
    g = saved;
    g.pad[1] = 0;
    r = compare(&saved,&g,1e-6);
    assert(r.failures == RESTORED && r.box_error == 1);
    g = saved;
    g.weights[0] += .01f;
    assert(compare(&saved,&g,1e-6).failures == WEIGHT);
    g = saved;
    ++g.box[0][0];
    assert(compare(&saved,&g,1e-6).failures == INPUT);
    g = saved;
    g.scale = NAN;
    assert(compare(&g,&g,1e-6).failures == INVALID);
    g = saved;
    for (int i = 0; i < 3; ++i)
        for (int c = 0; c < 2; ++c)
            for (int j = 0; j < 3; ++j) g.features[i][c][j] = 0;
    Graph other = g;
    other.silu = true;
    assert(compare(&g,&other,1e-6).failures == ACTIVATION);
    g.features[0][0][2] = g.features[0][1][2] = g.features[1][1][2] = .7f;
    s = compare(&g,&g,1e-6).ref.operating;
    assert(s.count == 2 && s.index[0] == 0 && s.cls[0] == 0 && s.cls[1] == 1);
    return 0;
}
