#ifndef ABLATION_H
#define ABLATION_H

#include <stdint.h>

enum { SLOW, BUSY, LOADS };
enum { ELIGIBLE, REJECT, PENDING, INVALID };
enum { LATENCY = 1, RATE = 2, UNIQUE = 4, CONTEXT = 8 };
enum phase { MISSING, STOPPED, COMPLETE };
enum seed { BASE, THIN, CUT, NEAR };

typedef struct {
    int load, repeat;
    enum phase phase;
    enum seed initial;
    const char *contract;  /* input, stack, head, calibration, decoder, order */
    int trained, epoch, updates, differences;
    int32_t ap, small, fps, p95_ms, unique_mib, context_mib; /* all in tenths */
} Run;

typedef struct {
    enum seed expected;
    Run rows[4];
} Arm;

typedef struct {
    double mean_ms, min_fps, peak_unique, peak_context;
} Metrics;

typedef struct {
    double ap_loss, small_loss;
    Metrics control[LOADS], candidate[LOADS];
    unsigned failures[LOADS];
} Comparison;

extern const Arm anchor, control, narrow, omit, local, early, partial;
int compare(const Arm *start, const Arm *trained, const Arm *trial, Comparison *out);

#endif
