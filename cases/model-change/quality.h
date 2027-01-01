#ifndef QUALITY_H
#define QUALITY_H

enum { REVIEW, REJECT, PENDING, INVALID };
typedef struct { int score, truth; } Entry; /* hundredths, 0 for a false positive */
typedef struct {
    int model, preprocess, output;
} Bundle;
typedef struct {
    int count, threshold, cohort, whole_ties;
    Entry rank[4];
} Arm;
typedef struct {
    double ap;
    int fn, fp;
    unsigned hits, budget_hits; /* bit zero represents g1 */
} Metrics;

extern const Arm baseline, proposal;
int attempt(Bundle *active, Bundle next, const Arm *a, const Arm *b,
            int diagnostic_budget, Metrics out[2]);

#endif
