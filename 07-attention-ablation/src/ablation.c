#include "ablation.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static const char contract[] = "tiles-f/toy-blue/grid/tiles-c/fixed/deck-h";

/* Expand the common columns of the synthetic CSV. */
#define ROW(load, rep, seed, epoch, ap, small, fps, ms, unique, context) \
    {load, rep, COMPLETE, seed, contract, (epoch) != 0, epoch, 12*(epoch), 0, \
     10*(ap), 10*(small), 10*(fps), 10*(ms), 10*(unique), 10*(context)}
const Arm anchor = {BASE, {
    ROW(SLOW,1,BASE,0,63,46,8,72,44,9), ROW(SLOW,2,BASE,0,63,46,8,74,44,9),
    ROW(BUSY,1,BASE,0,63,46,17,81,44,9), ROW(BUSY,2,BASE,0,63,46,17,83,44,9)}};
const Arm control = {BASE, {
    ROW(SLOW,1,BASE,7,64,47,8,70,45,9), ROW(SLOW,2,BASE,7,64,47,8,72,45,9),
    ROW(BUSY,1,BASE,7,64,47,17,79,45,9), ROW(BUSY,2,BASE,7,64,47,17,81,45,9)}};
const Arm narrow = {THIN, {
    ROW(SLOW,1,THIN,7,62,44,8,61,42,10), ROW(SLOW,2,THIN,7,62,44,8,63,42,10),
    ROW(BUSY,1,THIN,7,62,44,17,70,42,10), ROW(BUSY,2,THIN,7,62,44,17,72,42,10)}};
const Arm omit = {CUT, {
    ROW(SLOW,1,CUT,7,57,35,8,50,39,11), ROW(SLOW,2,CUT,7,57,35,8,52,39,11),
    ROW(BUSY,1,CUT,7,57,35,17,59,39,11), ROW(BUSY,2,CUT,7,57,35,17,61,39,11)}};
const Arm local = {NEAR, {
    ROW(SLOW,1,NEAR,7,61,43,8,57,44,10), ROW(SLOW,2,NEAR,7,61,43,8,59,44,10),
    ROW(BUSY,1,NEAR,7,61,43,17,66,44,10), {.load=BUSY, .repeat=2, .phase=STOPPED}}};
const Arm early = {THIN, {
    ROW(SLOW,1,THIN,7,61,43,8,60,41,9), ROW(SLOW,2,THIN,7,61,43,8,62,41,9),
    ROW(BUSY,1,THIN,3,61,43,17,69,41,9), ROW(BUSY,2,THIN,7,61,43,17,71,41,9)}};
const Arm partial = {NEAR, {
    ROW(SLOW,1,NEAR,7,62,44,8,58,43,9), ROW(SLOW,2,NEAR,7,62,44,8,60,43,9),
    ROW(BUSY,1,NEAR,7,62,44,17,67,43,9)}};
#undef ROW

static int summarize(const Arm *arm, int trained, Metrics out[LOADS])
{
    int seen[LOADS][2] = {{0}};
    int64_t sums[LOADS] = {0};
    for (int i = 0; i < 4; ++i) {
        const Run *r = &arm->rows[i];
        if (r->phase == MISSING)
            return PENDING;
        if (r->load < 0 || r->load >= LOADS || r->repeat < 1 || r->repeat > 2 ||
            seen[r->load][r->repeat - 1])
            return INVALID;
        seen[r->load][r->repeat - 1] = 1;
        if (r->phase == STOPPED || !r->contract)
            return PENDING;
        if (r->phase != COMPLETE || strcmp(r->contract, contract) ||
            r->initial != arm->expected || r->trained != trained ||
            r->epoch != 7 * trained || r->updates != 84 * trained || r->differences ||
            r->ap < 0 || r->ap > 1000 || r->small < 0 || r->small > 1000 ||
            r->fps <= 0 || r->p95_ms <= 0 || r->unique_mib <= 0 || r->context_mib <= 0)
            return INVALID;

        Metrics *m = &out[r->load];
        m->min_fps = m->min_fps ? fmin(m->min_fps, r->fps / 10.) : r->fps / 10.;
        sums[r->load] += r->p95_ms;
        m->peak_unique = fmax(m->peak_unique, r->unique_mib / 10.);
        m->peak_context = fmax(m->peak_context, r->context_mib / 10.);
    }
    for (int i = 0; i < LOADS; ++i) out[i].mean_ms = sums[i] / 20.;
    for (int i = 1; i < 4; ++i)
        if (arm->rows[i].ap != arm->rows[0].ap || arm->rows[i].small != arm->rows[0].small)
            return INVALID;
    return ELIGIBLE;
}

int compare(const Arm *start, const Arm *trained, const Arm *trial, Comparison *out)
{
    if (!start || !trained || !trial || !out || start->expected != BASE ||
        trained->expected != BASE || trial->expected < THIN || trial->expected > NEAR)
        return INVALID;
    Metrics baseline[LOADS] = {0};
    *out = (Comparison){0};
    int status = summarize(start, 0, baseline);
    if (!status) status = summarize(trained, 1, out->control);
    if (!status) status = summarize(trial, 1, out->candidate);
    if (status) return status;

    out->ap_loss = (start->rows[0].ap - trial->rows[0].ap) / 10.;
    out->small_loss = (start->rows[0].small - trial->rows[0].small) / 10.;
    int reject = out->ap_loss > 2 || out->small_loss > 3;
    const double cap_ms[] = {68, 77}, floor_fps[] = {8, 17};
    for (int i = 0; i < LOADS; ++i) {
        Metrics m = out->candidate[i];
        if (m.mean_ms >= out->control[i].mean_ms || m.mean_ms > cap_ms[i])
            out->failures[i] |= LATENCY;
        if (m.min_fps < floor_fps[i]) out->failures[i] |= RATE;
        if (m.peak_unique > 48) out->failures[i] |= UNIQUE;
        if (m.peak_context > 12) out->failures[i] |= CONTEXT;
        if (out->failures[i]) reject = 1;
    }
    return reject ? REJECT : ELIGIBLE;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--fault"))) return INVALID;
    Comparison c;
    int status = compare(&anchor, &control, argc == 2 ? &omit : &narrow, &c);
    if (status == PENDING || status == INVALID) return status;
    for (int i = 0; i < LOADS; ++i) {
        Metrics m = c.candidate[i];
        printf("%s mean p95 %g -> %g ms, min fps %g, peaks %g / %g MiB\n",
               i == SLOW ? "slow" : "busy", c.control[i].mean_ms, m.mean_ms,
               m.min_fps, m.peak_unique, m.peak_context);
    }
    printf("%s AP loss %g, small loss %g\n", status ? "REJECT" : "ELIGIBLE",
           c.ap_loss, c.small_loss);
    return status;
}
#endif
