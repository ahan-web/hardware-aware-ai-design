#include "replay.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

const Frame grid = {
    20, .60, .50,
    {{'p', {2,4,6,8}, {.88,.84}}, {'q', {2.5,4,6.5,8}, {.79,.11}},
     {'r', {8,4,12,6}, {.75,.09}}},
    {{true, 1, {{4,1,6,2}}}, {true, 1, {{1,1,3,3}}}}
};

/* Positive canvas sizes, default round-to-nearest-even mode. */
Geometry geometry(int width, int height)
{
    double scale = fmin(width / 6.0, height / 3.0);
    int w = (int)fmax(1, nearbyint(6 * scale));
    int h = (int)fmax(1, nearbyint(3 * scale));
    return (Geometry){w / 6.0, h / 3.0, (width - w) / 2, (height - h) / 2};
}

static bool probes(int stride, Geometry g, bool reverse)
{
    static const uint8_t bgr[60] = {
        8,17,29, 0,0,0, 0,0,0, 0,0,0, 0,0,0, 0,0,0, 77,77,
        0,0,0, 40,70,200, 40,70,200, 0,0,0, 180,60,10, 180,60,10, 77,77,
        0,0,0, 40,70,200, 40,70,200, 0,0,0, 0,0,0, 0,0,0, 77,77
    };
    uint8_t rgb[11][12][3] = {0};
    for (int y = 0; y < 3 * g.sy; ++y) {
        int row = (int)((y + .5) / g.sy) * stride;
        for (int x = 0; x < 6 * g.sx; ++x) {
            int start = row + 3 * (int)((x + .5) / g.sx);
            for (int k = 0; k < 3; ++k)
                rgb[y + g.top][x + g.left][k] = bgr[start + (reverse ? k : 2-k)];
        }
    }
    static const uint8_t checks[][5] = {
        {0,0,0,0,0}, {0,2,29,17,8}, {2,4,200,70,40}, {11,7,0,0,0},
        {9,5,10,60,180}, {2,7,200,70,40}, {2,8,0,0,0}
    };
    for (size_t i = 0; i < sizeof checks / sizeof *checks; ++i) {
        const uint8_t *p = checks[i];
        if (memcmp(rgb[p[1]][p[0]], p+2, 3)) return false;
    }
    return true;
}

Box transform(Box b, Geometry g, bool inverse)
{
    if (inverse)
        return (Box){(b.x-g.left)/g.sx, (b.y-g.top)/g.sy,
                     (b.right-g.left)/g.sx, (b.bottom-g.top)/g.sy};
    return (Box){b.x*g.sx+g.left, b.y*g.sy+g.top,
                 b.right*g.sx+g.left, b.bottom*g.sy+g.top};
}

static double area(Box b)
{
    return fmax(0, b.right-b.x) * fmax(0, b.bottom-b.y);
}

static double iou(Box a, Box b)
{
    Box common = {fmax(a.x,b.x), fmax(a.y,b.y),
                  fmin(a.right,b.right), fmin(a.bottom,b.bottom)};
    double overlap = area(common);
    return overlap / (area(a) + area(b) - overlap);
}

static int rank(const void *left, const void *right)
{
    const Detection *a = left, *b = right;
    if (a->score != b->score) return a->score > b->score ? -1 : 1;
    return a->id != b->id ? a->id - b->id : a->cls - b->cls;
}

const char *replay(const Frame *f, bool multi, enum Fault fault, bool trace, Result *out)
{
    *out = (Result){0};
    Geometry g = geometry(12, 11), inv = g;
    if (f->stride != 20) return "stride mismatch";
    if (!probes(f->stride, g, fault == CHANNELS)) return "RGB probe mismatch";
    if (fault == PADDING) inv.left = inv.top = 0;
    for (int c = 0; c < 2; ++c) {
        const Labels *l = &f->labels[c];
        if (l->n < 0 || l->n > 3) return "invalid label count";
        if (!l->reviewed) continue;
        out->counts[c].known = true;
        out->counts[c].fn = l->n;
        for (int i = 0; i < l->n; ++i) {
            Box b = l->truth[i], r = transform(transform(b,g,false),inv,true);
            if (fabs(b.x-r.x) > 1e-9 || fabs(b.y-r.y) > 1e-9 ||
                fabs(b.right-r.right) > 1e-9 || fabs(b.bottom-r.bottom) > 1e-9)
                return "padding round trip failed";
        }
    }
    Detection pool[6];
    int n = 0;
    for (int i = 0; i < 3; ++i) {
        Proposal p = f->proposals[i];
        int best = p.score[1] > p.score[0];
        for (int c = 0; c < 2; ++c) {
            if (!multi && c != best) {
                if (trace) printf("%c/%c competition lost to %c\n", p.id, 'A'+c, 'A'+best);
            } else if (p.score[c] < f->cutoff) {
                if (trace) printf("%c/%c below threshold\n", p.id, 'A'+c);
            } else {
                pool[n++] = (Detection){p.id, c, transform(p.box,inv,true), p.score[c]};
            }
        }
    }
    qsort(pool, n, sizeof *pool, rank);
    bool used[2][3] = {{false}};
    for (int i = 0; i < n; ++i) {
        Detection d = pool[i];
        int c = d.cls, j = 0;
        for (; j < out->n; ++j)
            if (out->kept[j].cls == c && iou(out->kept[j].box,d.box) > f->suppression)
                break;
        if (j < out->n) {
            if (trace) printf("%c/%c suppressed by %c/%c\n", d.id,'A'+c,out->kept[j].id,'A'+c);
            continue;
        }
        out->kept[out->n++] = d;
        if (trace) printf("%c/%c kept (%g,%g,%g,%g)\n", d.id,'A'+c,
                          d.box.x,d.box.y,d.box.right,d.box.bottom);
        if (!out->counts[c].known) continue;
        int target = -1;
        double best = 0;
        for (int k = 0; k < f->labels[c].n; ++k) {
            double match = iou(d.box,f->labels[c].truth[k]);
            if (!used[c][k] && match > best) {
                best = match;
                target = k;
            }
        }
        if (best >= .5) {
            used[c][target] = true;
            ++out->counts[c].tp;
            --out->counts[c].fn;
        } else ++out->counts[c].fp;
    }
    return NULL;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1],"--fault"))) return 2;
    Frame f = grid;
    printf("grid-7 37 ms\n");
    for (int multi = 0; multi < 2; ++multi) {
        Result r;
        puts(multi ? "multi" : "top");
        const char *why = replay(&f, multi, argc == 2 ? PADDING : NONE, true, &r);
        if (why) { puts(why); return 1; }
        for (int c = 0; c < 2; ++c) {
            if (!r.counts[c].known) { puts("unknown review"); return 1; }
            printf("%c TP FP FN %d %d %d\n",'A'+c,r.counts[c].tp,r.counts[c].fp,r.counts[c].fn);
            if (multi && r.counts[c].fn) {
                printf("missed truth %c\n", 'A'+c);
                return 1;
            }
        }
    }
    return 0;
}
#endif
