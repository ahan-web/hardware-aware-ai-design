#include "quality.h"
#include <stdio.h>

const Arm baseline = {4, 70, 3, 1, {{97,0}, {91,1}, {88,2}, {76,3}}};
const Arm proposal = {4, 70, 3, 1, {{95,1}, {85,2}, {42,3}, {38,0}}};

static int score(const Arm *arm, int budget, Metrics *out)
{
    if (arm->threshold != 70 || arm->cohort != 3 || arm->whole_ties != 1 ||
        arm->count < 0 || arm->count > 4) return INVALID;

    unsigned hits = 0;
    int tp = 0, end = 0;
    *out = (Metrics){.fn = 3};
    while (end < arm->count) {
        int value = arm->rank[end].score;
        if (value < 0 || value > 100 ||
            (end && value > arm->rank[end-1].score)) return INVALID;
        int before = tp;
        do {
            int id = arm->rank[end++].truth;
            if (id < 0 || id > 3) return INVALID;
            if (id) {
                unsigned bit = 1u << (id - 1);
                if (hits & bit) return INVALID;
                hits |= bit;
                ++tp;
            }
        } while (end < arm->count && arm->rank[end].score == value);
        out->ap += (tp - before) * tp / (3.0 * end);
        if (value >= arm->threshold) {
            out->hits = hits;
            out->fn = 3 - tp;
            out->fp = end - tp;
        }
        if (end - tp <= budget) out->budget_hits = hits;
    }
    return arm->count == 4 ? REVIEW : PENDING;
}

static int compatible(Bundle bundle, int version)
{
    return bundle.model == version && bundle.preprocess == version && bundle.output == version;
}

int attempt(Bundle *active, Bundle next, const Arm *a, const Arm *b,
            int diagnostic_budget, Metrics out[2])
{
    if (!compatible(*active, 1) || !compatible(next, 2) || diagnostic_budget < 0)
        return INVALID;
    int first = score(a, diagnostic_budget, &out[0]);
    int second = score(b, diagnostic_budget, &out[1]);
    if (first == INVALID || second == INVALID) return INVALID;
    if (first == PENDING || second == PENDING) return PENDING;
    if (out[1].fn > out[0].fn || out[1].fp > 1) return REJECT;
    *active = next;
    return REVIEW;
}

#ifndef LAB_NO_MAIN
int main(void)
{
    Bundle active = {1,1,1}, next = {2,2,2};
    Metrics out[2];
    int status = attempt(&active, next, &baseline, &proposal, 1, out);
    if (status == REJECT || status == REVIEW) {
        for (int i = 0; i < 2; ++i)
            printf("%c AP=%.6f FN=%d FP=%d\n", "AB"[i], out[i].ap, out[i].fn, out[i].fp);
        printf("lost mask=%u gained mask=%u\n", out[0].hits & ~out[1].hits,
               out[1].hits & ~out[0].hits);
    }
    const char *labels[] = {"REVIEW", "REJECT", "PENDING", "INVALID"};
    printf("%s simulated active v%d\n", labels[status], active.model);
    return status;
}
#endif
