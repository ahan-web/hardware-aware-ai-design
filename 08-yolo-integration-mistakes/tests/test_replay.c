#include "replay.h"
#include <assert.h>
#include <math.h>
#include <stdlib.h>

static Entry find(const Trace *t, char site, char label)
{
    for (int i = 0; i < t->count; ++i)
        if (t->entries[i].site == site && t->entries[i].label == label)
            return t->entries[i];
    abort();
}

int main(void)
{
    Trace t;
    assert(replay(&frame, .5, false, false, "12", &t) == 0);
    assert(find(&t,'p','A').target == '1' && find(&t,'p','B').target == '2');
    assert(find(&t,'q','A').reason == SUPPRESSED && find(&t,'r','B').reason == BELOW);
    assert(find(&t,'s','C').reason == UNREVIEWED && find(&t,'t','A').reason == UNMATCHED);
    assert(replay(&frame, .42, false, false, "123", &t) == 0);
    assert(replay(&frame, .42001, false, false, "3", &t) == 1);
    assert(replay(&frame, .5, false, false, "3", &t) == 1);
    assert(replay(&frame, .5, false, false, "4", &t) == 2);
    assert(replay(&frame, .5, false, false, "34", &t) == 2 && t.missed[2]);
    assert(replay(&frame, .5, false, false, "5", &t) == 3);
    assert(replay(&frame, .42, true, false, "2", &t) == 1);
    assert(find(&t,'p','B').reason == BLOCKED_BY_SITE_WINNER);
    assert(replay(&frame, .5, false, true, "2", &t) == 1);
    Entry e = find(&t,'p','B');
    assert(e.reason == SUPPRESSED && e.blocker == 0 && t.entries[0].label == 'A');

    Frame f = frame;
    f.sites[1].scores[0].label = 'B';
    assert(replay(&f, .5, true, false, "2", &t) == 0 && find(&t,'q','B').target == '2');
    assert(replay(&f, .5, true, true, "2", &t) == 1 && find(&t,'q','B').reason == SUPPRESSED);
    f = frame;
    f.sites[1].box.x = 2;
    f.sites[1].box.right = f.targets[0].box.right = 6;
    assert(iou(f.sites[0].box, f.sites[1].box) == .5);
    assert(replay(&f, .5, false, false, "1", &t) == 0);
    assert(find(&t,'p','A').target == '1' && find(&t,'q','A').reason == UNMATCHED);
    f.sites[0].scores[0] = (Score){'B',.81};
    f.sites[0].scores[1] = (Score){'A',.81};
    assert(replay(&f, .5, true, false, "2", &t) == 1 && find(&t,'p','B').reason == BLOCKED_BY_SITE_WINNER);
    f.sites[0].scores[0].value = NAN;
    assert(replay(&f, .5, true, false, "2", &t) == 3);
    f = frame;
    f.sites[0].box.right = 2;
    assert(replay(&f, .5, true, false, "2", &t) == 3);
    return 0;
}
