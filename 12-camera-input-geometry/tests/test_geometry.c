#include "geometry.h"
#include <assert.h>
#include <math.h>

static void check(Box b, double x, double y, double right, double bottom)
{
    double expected[] = {x, y, right, bottom};
    for (int i = 0; i < 4; ++i) assert(fabs(b.edge[i] - expected[i]) <= 1e-9);
}

int main(void)
{
    Experiment e;
    assert(experiment(false, &e) == 0);
    check(e.rotated, 15,3,21,9);
    check(half_turn(e.rotated, e.captured.size), 3,3,9,9);
    for (int x = 0; x < 24; ++x)
        assert(e.captured.pixel[3][x] == (x >= 15 && x < 21 ? 240 : 0));
    assert(e.preview.pixel[0][0] == 40 && e.captured.pixel[0][0] == 160);
    Image mirror;
    orient(&e.preview, true, false, &mirror);
    assert(mirror.pixel[0][0] == 80);
    orient(&e.preview, false, true, &mirror);
    assert(mirror.pixel[0][0] == 120);
    assert(e.turned.pixel[7][12] == 240 && e.turned.pixel[7][3] == 0);
    assert(e.upright.pixel[7][3] == 240);
    check(e.tall, 2,5,6,11);
    check(e.square, 2,6,6,10);
    check(e.back, 3,3,9,9);
    check(e.restored, 3,3,9,9);
    assert(fabs(e.twice.pixel[5][2] - 140.9375) < 1e-9 && e.once.pixel[5][2] == 240);
    assert(e.once.pixel[7][3] == e.twice.pixel[7][3] && e.twice.pixel[0][3] == 0);
    assert(experiment(true, &e) == 1);
    check(e.back, 3,1.5,9,10.5);
    Fit f;
    assert(fit((Size){8,4}, (Size){10,10}, &f) && f.content.h == 5 && f.top == 2);
    assert(fit((Size){8,4}, (Size){5,5}, &f) && f.content.h == 2);
    /* On binary64, 11 * (15 / 22) lands just below the tie. */
    assert(fit((Size){22,11}, (Size){15,15}, &f));
    assert(f.content.h == (11 * (15.0 / 22) < 7.5 ? 7 : 8));
    assert(!fit((Size){0,4}, (Size){5,5}, &f));
    assert(!fit((Size){24,1}, (Size){1,1}, &f));
    assert(!fit((Size){25,4}, (Size){5,5}, &f));
    return 0;
}
