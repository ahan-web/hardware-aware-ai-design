#include "parity.h"
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

_Static_assert(FLT_RADIX == 2 && FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128,
               "requires binary32 float");

const Graph saved = {
    {{2,4,10,12},{3,4,11,12},{14,4,18,8}},
    {{{0,0,.7500000596046448f},{0,0,.2f}},
     {{4,-4,.7500001192092896f},{0,0,.3f}},
     {{0,0,.1f},{0,0,.9f}}},
    {1,1,1}, {0,2}, 2, false, false
};

/* Force separate rounding at each node, including the products. */
static float f32(double x)
{
    if (!isfinite(x) || fabs(x) > FLT_MAX) return NAN;
    volatile float rounded = (float)x;
    return rounded;
}

static float score(const Graph *g, const float x[3])
{
    float a = f32((double)x[0]*g->weights[0]);
    float b = f32((double)x[1]*g->weights[1]);
    float c = f32((double)x[2]*g->weights[2]);
    float z = g->regroup ? f32(a + (double)f32((double)b+c))
                         : f32((double)f32((double)a+b) + c);
    if (!g->silu) return z;
    float denominator = f32(1.0 + f32(exp(-(double)z)));
    return f32((double)z / denominator);
}

static double area(const float b[4])
{
    return ((double)b[2]-b[0]) * ((double)b[3]-b[1]);
}

static double iou(const float a[4], const float b[4])
{
    double overlap = 1;
    for (int j = 0; j < 2; ++j)
        overlap *= fmax(0, fmin(a[j+2],b[j+2]) - fmax(a[j],b[j]));
    return overlap / (area(a)+area(b)-overlap);
}

static void append(Selection *s, int i, int c)
{
    s->index[s->count] = i;
    s->cls[s->count++] = c;
}

static bool forward(const Graph *g, Output *out)
{
    if (!isfinite(g->scale) || g->scale <= 0) return false;
    int cls[3], order[3];
    float best[3];
    for (int i = 0; i < 3; ++i) {
        for (int j = 0; j < 4; ++j) {
            out->raw[i][j] = g->box[i][j];
            float offset = f32((double)out->raw[i][j] - g->pad[j%2]);
            out->box[i][j] = f32((double)offset / g->scale);
            if (!isfinite(out->box[i][j])) return false;
        }
        if (out->box[i][2] <= out->box[i][0] || out->box[i][3] <= out->box[i][1])
            return false;
        for (int c = 0; c < 2; ++c) {
            out->score[i][c] = score(g,g->features[i][c]);
            if (!isfinite(out->score[i][c])) return false;
        }
        cls[i] = out->score[i][1] > out->score[i][0];
        best[i] = out->score[i][cls[i]];
        int k = i;
        while (k && best[i] > best[order[k-1]]) {
            order[k] = order[k-1];
            --k;
        }
        order[k] = i;
    }
    for (int k = 0; k < 3; ++k) {
        int i = order[k];
        append(&out->ranked,i,cls[i]);
        bool blocked = false;
        for (int j = 0; j < out->kept.count; ++j) {
            int prev = out->kept.index[j];
            if (cls[i] == cls[prev] && iou(out->box[i],out->box[prev]) > .5)
                blocked = true;
        }
        if (blocked) continue;
        append(&out->kept,i,cls[i]);
        if (best[i] >= .70f) append(&out->operating,i,cls[i]);
    }
    return true;
}

static bool same(Selection a, Selection b)
{
    if (a.count != b.count) return false;
    for (int i = 0; i < a.count; ++i)
        if (a.index[i] != b.index[i] || a.cls[i] != b.cls[i]) return false;
    return true;
}

Comparison compare(const Graph *a, const Graph *b, double score_limit)
{
    Comparison r = {0};
    for (int i = 0; i < 3; ++i) {
        for (int j = 0; j < 4; ++j)
            if (a->box[i][j] != b->box[i][j]) return (Comparison){.failures=INPUT};
        for (int c = 0; c < 2; ++c)
            for (int j = 0; j < 3; ++j)
                if (a->features[i][c][j] != b->features[i][c][j])
                    return (Comparison){.failures=INPUT};
    }
    for (int j = 0; j < 3; ++j)
        if (a->weights[j] != b->weights[j]) return (Comparison){.failures=WEIGHT};
    if (!isfinite(score_limit) || score_limit < 0 ||
        !forward(a,&r.ref) || !forward(b,&r.candidate))
        return (Comparison){.failures=INVALID};
    if (a->silu != b->silu) r.failures |= ACTIVATION;
    Output *x = &r.ref, *y = &r.candidate;
    for (int i = 0; i < 3; ++i) {
        /* The raw box branch passes the input through unchanged. */
        for (int j = 0; j < 4; ++j) {
            r.raw_error = fmax(r.raw_error,fabs((double)x->raw[i][j]-y->raw[i][j]));
            r.box_error = fmax(r.box_error,fabs((double)x->box[i][j]-y->box[i][j]));
        }
        for (int c = 0; c < 2; ++c)
            r.score_error = fmax(r.score_error,fabs((double)x->score[i][c]-y->score[i][c]));
    }
    if (r.raw_error > 1e-5) r.failures |= RAW;
    if (r.box_error > 1e-5) r.failures |= RESTORED;
    if (r.score_error > score_limit) r.failures |= SCORE;
    if (!same(x->ranked,y->ranked)) r.failures |= RANK;
    if (!same(x->kept,y->kept)) r.failures |= NMS;
    if (!same(x->operating,y->operating)) r.failures |= OPERATING;
    return r;
}

#ifndef LAB_NO_MAIN
static void show(const char *stage, Selection s)
{
    printf("%s",stage);
    for (int i = 0; i < s.count; ++i) printf(" %d/%c",s.index[i],'A'+s.cls[i]);
    puts("");
}

int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1],"--fault"))) return 2;
    Graph candidate = saved;
    candidate.regroup = argc == 2;
    Comparison r = compare(&saved,&candidate,1e-6);
    printf("max abs raw %.9g restored %.9g score %.9g\n",r.raw_error,r.box_error,r.score_error);
    show("rank",r.candidate.ranked);
    show("NMS",r.candidate.kept);
    show("operating",r.candidate.operating);
    if (r.failures & RANK) puts("rank mismatch");
    if (r.failures & NMS) puts("NMS mismatch");
    if (r.failures & OPERATING) puts("operating mismatch");
    return r.failures != 0;
}
#endif
