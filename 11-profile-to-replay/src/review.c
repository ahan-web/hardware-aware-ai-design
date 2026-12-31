#include "review.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

const Replay example = {
    .profile = {3,8,2}, .target = MIX, .limit = 14, .minimum = 2,
    .ids = {{'p','q'}, {'r','s'}}, .count = 4,
    .pairs = {
        {EVEN, AB, {{'p',6,13},{'q',4,12}}, {{'p',6,11},{'q',4,11}}},
        {EVEN, BA, {{'p',6,12},{'q',4,12}}, {{'p',6,11},{'q',4,11}}},
        {BURST,AB, {{'r',3,14},{'s',8,13}}, {{'r',3,12},{'s',8,12}}},
        {BURST,BA, {{'r',3,14},{'s',8,14}}, {{'r',3,12},{'s',8,14}}}
    }
};

int review(const Replay *plan, Report *out)
{
    if (!plan || !out) return INVALID;
    *out = (Report){0};
    if (plan->target < 0 || plan->target >= STAGES || plan->count < 0 ||
        plan->count > PAIRS || plan->limit <= 0 || plan->minimum <= 0) return INVALID;
    for (int i = 0; i < STAGES; ++i)
        if (plan->profile[i] <= 0 || plan->profile[i] > plan->profile[plan->target])
            return INVALID;
    for (int load = 0; load < LOADS; ++load) {
        const char *ids = plan->ids[load];
        if (!ids[0] || !ids[1] || ids[0] == ids[1]) return INVALID;
    }

    bool rejected = false;
    int32_t controls[LOADS][FRAMES] = {{0}};
    for (int i = 0; i < plan->count; ++i) {
        const Pair *p = &plan->pairs[i];
        int load = p->load, order = p->order;
        if (load < 0 || load >= LOADS || order < 0 || order >= ORDERS) return INVALID;
        Finding *f = &out->pair[load][order];
        if (f->present) return INVALID;
        f->present = true;
        for (int j = 0; j < FRAMES; ++j) {
            Row a = p->a[j], b = p->b[j];
            if (a.id != plan->ids[load][j] || b.id != a.id || a.ticks <= 0 || b.ticks <= 0)
                return INVALID;
            if (out->pair[load][1 - order].present && controls[load][j] != a.result)
                return INVALID;
            controls[load][j] = a.result;
            if (a.result != b.result) f->faults[j] |= OUTPUT;
            if (b.ticks > plan->limit) f->faults[j] |= DEADLINE;
            f->saved += (int64_t)a.ticks - b.ticks;
            if (f->faults[j]) rejected = true;
        }
        f->shortfall = f->saved < plan->minimum;
        if (f->shortfall) rejected = true;
    }
    /* A malformed record wins over a known failure, which wins over a gap. */
    if (rejected) return REJECT;
    return plan->count < PAIRS ? PENDING : REVIEW;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--fault"))) return INVALID;
    Replay plan = example;
    if (argc == 2) plan.pairs[3].b[1].ticks = 15;
    Report out;
    int status = review(&plan, &out);
    if (status == INVALID) return status;
    for (int load = 0; load < LOADS; ++load) {
        for (int order = 0; order < ORDERS; ++order) {
            Finding f = out.pair[load][order];
            printf("%s %s", load == EVEN ? "even" : "burst", order == AB ? "AB" : "BA");
            if (!f.present) {
                puts(" missing");
                continue;
            }
            printf(" ticks saved %" PRId64, f.saved);
            if (f.shortfall) printf(" (below minimum)");
            for (int j = 0; j < FRAMES; ++j) {
                if (f.faults[j] & OUTPUT) printf(" %c output mismatch", plan.ids[load][j]);
                if (f.faults[j] & DEADLINE) printf(" %c missed deadline", plan.ids[load][j]);
            }
            putchar('\n');
        }
    }
    puts(status == REVIEW ? "review" : status == REJECT ? "reject" : "pending");
    return status;
}
#endif
