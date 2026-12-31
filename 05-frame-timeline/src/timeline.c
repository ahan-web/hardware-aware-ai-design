#include "timeline.h"
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <inttypes.h>

Trace schedule(void)
{
    Trace t = {.count=FRAMES, .offset_ms=5000, .deadline_ms=145};
    const int offsets[] = {0,6,15,27,81,91,106,121};
    for (int k = 0; k < FRAMES; ++k) {
        Frame *f = &t.rows[k];
        f->id = k-1;
        /* C truncates negative division toward zero. Floor the pre-roll. */
        int32_t start = (1000L*f->id - (f->id < 0 ? FPS-1 : 0)) / FPS;
        for (int e = 0; e < EVENTS; ++e) f->ms[e] = start + offsets[e];
        f->ms[RECEIVE] += t.offset_ms;
    }
    return t;
}

bool delay_fetch(Frame *f, int32_t delay_ms)
{
    Frame copy = *f;
    for (int e = FETCH; e < EVENTS; ++e) {
        int64_t shifted = (int64_t)f->ms[e] + delay_ms;
        if (f->ms[e] == MISSING || shifted <= INT32_MIN || shifted > INT32_MAX)
            return false;
        copy.ms[e] = (int32_t)shifted;
    }
    *f = copy;
    return true;
}

static bool inside(int64_t ms)
{
    return ms >= 0 && ms < 1000*SECONDS;
}

static int ascending(const void *a, const void *b)
{
    int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return (x > y) - (x < y);
}

static int64_t p95(int64_t *values, int n)
{
    if (!n) return -1;
    qsort(values,n,sizeof *values,ascending);
    return values[(95*n+99)/100-1];
}

Report audit(const Trace *t)
{
    Report r = {0};
    if (t->offset_ms == MISSING) return (Report){.issues=CLOCK};
    if (t->count < 0 || t->count > FRAMES || t->deadline_ms < 0)
        return (Report){.issues=INVALID};
    int64_t age[FRAMES], camera[FRAMES];
    for (int i = 0; i < t->count; ++i) {
        const Frame *f = &t->rows[i];
        for (int j = 0; j < i; ++j)
            if (f->id == t->rows[j].id) return (Report){.issues=DUPLICATE,.id=f->id};
        int64_t ms[EVENTS];
        for (int e = 0; e < EVENTS; ++e) {
            ms[e] = f->ms[e];
            if (e == RECEIVE && f->ms[e] != MISSING) ms[e] -= t->offset_ms;
        }
        int64_t previous = INT64_MIN;
        for (int e = 0; e < EVENTS; ++e) {
            if (f->ms[e] == MISSING) {
                if (e < DONE) return (Report){.issues=PARTIAL,.id=f->id,.event=e};
                if (!(r.issues & ABSENT)) {
                    r.issues |= ABSENT;
                    r.id = f->id;
                    r.event = e;
                }
                continue;
            }
            if (ms[e] < previous)
                return (Report){.issues=REVERSE,.id=f->id,.event=e};
            previous = ms[e];
        }

        bool arrival = inside(ms[RESERVE]), done = inside(ms[DONE]);
        r.arrivals += arrival;
        r.completed += done;
        r.both += arrival && done;
        r.displays += inside(ms[DISPLAY]);
        r.receipts += inside(ms[RECEIVE]);
        if (done) ++r.bins[ms[DONE]/1000];
        if (done && !arrival) r.incoming[r.n_in++] = f->id;
        if (!arrival) continue;
        if (f->id < 0 || f->id >= FPS*SECONDS) r.issues |= IDS;
        if (f->ms[DONE] == MISSING) continue;
        if (ms[DONE] >= 1000*SECONDS) r.outgoing[r.n_out++] = f->id;
        int64_t elapsed = ms[DONE] - ms[RESERVE];
        age[r.samples] = elapsed;
        camera[r.samples++] = ms[DONE] - ms[CAMERA];
        if (elapsed > t->deadline_ms) {
            r.issues |= LATE;
            r.late_id = f->id;
            r.late_ms = elapsed;
        }
    }
    /* Uniqueness plus range and count establish the exact reservation set. */
    if (r.arrivals != FPS*SECONDS) r.issues |= IDS;
    for (int i = 0; i < SECONDS; ++i)
        if (r.bins[i] < FPS) r.issues |= SHORT;
    r.reserve_p95 = p95(age,r.samples);
    r.camera_p95 = p95(camera,r.samples);
    return r;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1],"--fault"))) return 2;
    Trace t = schedule();
    if (argc == 2 && !delay_fetch(&t.rows[8],95)) return 1;
    Report r = audit(&t);
    printf("reservations=%d completions=%d both=%d",r.arrivals,r.completed,r.both);
    for (int i = 0; i < r.n_in; ++i) printf(" carry_in=%d",r.incoming[i]);
    for (int i = 0; i < r.n_out; ++i) printf(" carry_out=%d",r.outgoing[i]);
    printf("\nbins=%d,%d fps=%g display=%d receive=%d\n",r.bins[0],r.bins[1],
           (double)r.completed/SECONDS,r.displays,r.receipts);
    if (r.samples)
        printf("samples=%d reserve_p95_ms=%" PRId64 " camera_p95_ms=%" PRId64 "\n",
               r.samples,r.reserve_p95,r.camera_p95);
    else puts("p95 unavailable");
    if (r.issues & LATE)
        printf("ID %d deadline exceeded at %" PRId64 " ms\n",r.late_id,r.late_ms);
    return r.issues != 0;
}
#endif
