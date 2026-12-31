#include "tiles.h"
#include <assert.h>
#include <math.h>
#include <string.h>

int main(void)
{
    Scene rows[18];
    memcpy(rows,manifest,sizeof rows);
    assert(!audit(rows));
    const char *why;
    rows[17].scene = rows[0].scene;
    why = audit(rows);
    assert(why && !strcmp(why,"scene leakage"));
    rows[17] = manifest[17];
    rows[17].source = rows[0].source;
    why = audit(rows);
    assert(why && !strcmp(why,"source leakage"));
    rows[17] = manifest[17];
    rows[17].id = rows[0].id;
    why = audit(rows);
    assert(why && !strcmp(why,"duplicate ID"));
    rows[17] = manifest[17];
    rows[17].replace = "AA";
    assert(audit(rows));
    rows[17] = manifest[17];
    rows[0].reviewed = 1;
    assert(audit(rows));
    rows[0] = manifest[0];

    const Metrics expected[] = {
        {9,6,0,0,6,.408297}, {9,6,0,0,6,.591667},
        {9,6,3,1,3,.883333}, {9,6,4,0,2,.944444},
        {9,6,5,1,1,.883333}, {9,6,3,0,3,.885714}
    };
    Model models[] = {initial, fit(rows,false), fit(rows,true)};
    Scene *eval = rows+8;
    Prediction p[10];
    Metrics r;
    for (int m = 0; m < 3; ++m) {
        predict(eval,&models[m],p);
        for (int c = 0; c < 2; ++c) {
            Metrics e = expected[2*m+c];
            assert(evaluate(eval,p,c,&r));
            assert(r.reviewed == e.reviewed && r.positives == e.positives);
            assert(r.tp == e.tp && r.fp == e.fp && r.fn == e.fn);
            assert(fabs(r.ap-e.ap) <= 5e-7);
        }
    }
    Prediction reversed[10];
    for (int i = 0; i < 10; ++i) reversed[i] = p[9-i];
    assert(!evaluate(eval,reversed,0,&r));
    for (int i = 0; i < 10; ++i) eval[i].reviewed = 1;
    assert(evaluate(eval,p,1,&r) && !r.reviewed && isnan(r.ap));
    eval[0].reviewed = 3;
    eval[0].tiles = "..";
    p[0].score[0][1] = .65;
    p[0].score[1][1] = .64;
    assert(evaluate(eval,p,1,&r) && r.fp == 1 && isnan(r.ap));
    eval[0].tiles = ".B";
    p[0].score[1][1] = .65;
    assert(evaluate(eval,p,1,&r) && r.fp == 1 && r.tp == 1 && r.ap == .5);
    return 0;
}
