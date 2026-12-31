#include "replay.h"
#include <assert.h>
#include <math.h>
#include <string.h>

int main(void)
{
    Geometry g = geometry(9,11);
    assert(g.sx == 1.5 && g.sy == 4.0/3 && g.top == 3 && g.left == 0);
    Box b = grid.labels[1].truth[0];
    Box r = transform(transform(b,g,false),g,true);
    assert(fabs(r.y-1) <= 1e-9 && fabs(r.bottom-3) <= 1e-9);

    Frame f = grid;
    Result out;
    assert(!replay(&f,false,NONE,false,&out));
    assert(out.n == 2 && out.kept[0].id == 'p' && out.kept[1].id == 'r');
    assert(out.counts[0].tp == 1 && out.counts[0].fp == 1 && !out.counts[0].fn);
    assert(!out.counts[1].tp && !out.counts[1].fp && out.counts[1].fn == 1);
    assert(!replay(&f,true,NONE,false,&out));
    assert(out.n == 3 && out.counts[1].tp == 1 && !out.counts[1].fn);
    assert(out.counts[0].fp == 1 && out.counts[0].tp == 1);
    f.cutoff = 0;
    assert(!replay(&f,false,NONE,false,&out) && out.counts[1].fn == 1);
    f.cutoff = .75;
    f.suppression = 7.0/9;
    assert(!replay(&f,false,NONE,false,&out) && out.n == 3 && out.kept[1].id == 'q');
    f.proposals[0].score[1] = .88;
    f.labels[0].n = 0;
    f.labels[1].reviewed = false;
    assert(!replay(&f,false,NONE,false,&out));
    assert(out.counts[0].fp == 3 && !out.counts[1].known);
    f = grid;
    f.labels[0].truth[0].right = 5;
    assert(!replay(&f,false,NONE,false,&out) && out.counts[0].tp == 1);
    const char *why;
    why = replay(&f,false,PADDING,false,&out);
    assert(why && strstr(why,"padding"));
    why = replay(&f,false,CHANNELS,false,&out);
    assert(why && strstr(why,"RGB"));
    --f.stride;
    why = replay(&f,false,NONE,false,&out);
    assert(why && strstr(why,"stride"));
    return 0;
}
