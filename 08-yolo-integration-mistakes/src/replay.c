#include "replay.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const Frame frame = {
    {{'p',{2,2,10,10},2,{{'A',.91},{'B',.73}}},
     {'q',{3,2,11,10},1,{{'A',.81}}},
     {'r',{17,3,21,7},1,{{'B',.42}}},
     {'s',{9,14,13,18},1,{{'C',.88}}},
     {'t',{23,4,26,8},1,{{'A',.55}}}},
    {{'1','A',{2,2,10,10}}, {'2','B',{3,2,11,10}},
     {'3','B',{17,3,21,7}}, {'4','C',{9,14,13,18}}},
    "AB"
};

static double area(Box b)
{
    return (b.right - b.x) * (b.bottom - b.y);
}

static bool valid(Box b)
{
    return b.x >= -1e6 && b.y >= -1e6 && b.x < b.right && b.y < b.bottom &&
           b.right <= 1e6 && b.bottom <= 1e6 && area(b) > 0;
}

double iou(Box a, Box b)
{
    double w = fmin(a.right, b.right) - fmax(a.x, b.x);
    double h = fmin(a.bottom, b.bottom) - fmax(a.y, b.y);
    double overlap = fmax(0, w) * fmax(0, h);
    return overlap / (area(a) + area(b) - overlap);
}

static int priority(const void *left, const void *right)
{
    const Entry *a = left, *b = right;
    if (a->score != b->score) return a->score > b->score ? -1 : 1;
    if (a->site != b->site) return a->site < b->site ? -1 : 1;
    return (a->label > b->label) - (a->label < b->label);
}


static bool identifier(char c)
{
    return c && c != '/';
}

int replay(const Frame *f, double cutoff, bool top_only, bool agnostic,
           const char *required, Trace *out)
{
    if (!f || !out) return 3;
    *out = (Trace){0};
    if (!(cutoff >= 0 && cutoff <= 1) || !f->reviewed || !required) return 3;
    for (int i = 0; i < TARGETS; ++i) {
        Target t = f->targets[i];
        if (!identifier(t.id) || !identifier(t.label) || !valid(t.box)) return 3;
        for (int j = 0; j < i; ++j)
            if (t.id == f->targets[j].id) return 3;
        out->missed[i] = strchr(f->reviewed, t.label) != NULL;
    }
    Entry *entries = out->entries;
    for (int i = 0; i < SITES; ++i) {
        const Site *s = &f->sites[i];
        if (!identifier(s->id) || !valid(s->box) || s->count < 1 || s->count > PER_SITE)
            return 3;
        for (int j = 0; j < i; ++j)
            if (s->id == f->sites[j].id) return 3;
        for (int j = 0; j < s->count; ++j) {
            Score score = s->scores[j];
            if (!identifier(score.label) || !(score.value >= 0 && score.value <= 1))
                return 3;
            for (int k = 0; k < j; ++k)
                if (score.label == s->scores[k].label) return 3;
            entries[out->count++] = (Entry){s->id, score.label, score.value, UNMATCHED, -1, 0, s->box};
        }
    }

    /* The first entry for each site wins even if it later fails the cutoff. */
    qsort(entries, out->count, sizeof *entries, priority);
    for (int i = 0; i < out->count; ++i) {
        Entry *e = &entries[i];
        if (top_only) {
            for (int j = 0; j < i; ++j)
                if (entries[j].site == e->site) {
                    e->reason = BLOCKED_BY_SITE_WINNER;
                    e->blocker = j;
                    break;
                }
            if (e->reason == BLOCKED_BY_SITE_WINNER) continue;
        }
        if (e->score < cutoff) {
            e->reason = BELOW;
            continue;
        }
        Box b = e->box;
        for (int j = 0; j < i; ++j) {
            Entry prior = entries[j];
            if (prior.reason == BLOCKED_BY_SITE_WINNER || prior.reason == BELOW ||
                prior.reason == SUPPRESSED) continue;
            if ((agnostic || prior.label == e->label) && iou(b, prior.box) > .5) {
                e->reason = SUPPRESSED;
                e->blocker = j;
                break;
            }
        }
        if (e->reason == SUPPRESSED) continue;
        if (!strchr(f->reviewed, e->label)) {
            e->reason = UNREVIEWED;
            continue;
        }
        int best = -1;
        double overlap = .5;
        for (int j = 0; j < TARGETS; ++j) {
            Target t = f->targets[j];
            if (!out->missed[j] || t.label != e->label) continue;
            double v = iou(b, t.box);
            if (v > overlap || (v == overlap && (best < 0 || t.id < f->targets[best].id))) {
                best = j;
                overlap = v;
            }
        }
        if (best >= 0) {
            e->reason = MATCHED;
            e->target = f->targets[best].id;
            out->missed[best] = false;
        }
    }
    bool pending = false, failed = false;
    for (; *required; ++required) {
        int i = 0;
        while (i < TARGETS && f->targets[i].id != *required) ++i;
        if (i == TARGETS) return 3;
        if (!strchr(f->reviewed, f->targets[i].label)) pending = true;
        if (out->missed[i]) failed = true;
    }
    return pending ? 2 : failed;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--fault"))) return 3;
    Trace trace;
    int status = replay(&frame, .5, false, argc == 2, "12", &trace);
    const char *why[] = {"site winner", "below threshold", "suppressed by",
                         "kept, unreviewed", "kept, unmatched", "kept, matched"};
    for (int i = 0; i < trace.count; ++i) {
        Entry e = trace.entries[i];
        printf("%c/%c %g %s", e.site, e.label, e.score, why[e.reason]);
        if (e.blocker >= 0) {
            Entry prior = trace.entries[e.blocker];
            printf(" %c/%c", prior.site, prior.label);
        }
        if (e.target) printf(" g%c", e.target);
        putchar('\n');
    }
    for (int i = 0; i < TARGETS; ++i)
        if (trace.missed[i]) printf("reviewed miss g%c\n", frame.targets[i].id);
    return status;
}
#endif
