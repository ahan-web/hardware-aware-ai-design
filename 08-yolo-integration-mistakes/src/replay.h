#ifndef REPLAY_H
#define REPLAY_H

#include <stdbool.h>

enum { SITES = 5, TARGETS = 4, PER_SITE = 2, CAP = SITES * PER_SITE };
typedef struct { double x, y, right, bottom; } Box;
typedef struct { char label; double value; } Score;
typedef struct { char id; Box box; int count; Score scores[PER_SITE]; } Site;
typedef struct { char id, label; Box box; } Target;
typedef struct {
    Site sites[SITES];
    Target targets[TARGETS];
    const char *reviewed;
} Frame;

enum reason { BLOCKED_BY_SITE_WINNER, BELOW, SUPPRESSED, UNREVIEWED, UNMATCHED, MATCHED };
typedef struct {
    char site, label;
    double score;
    enum reason reason;
    int blocker; /* index in the sorted trace */
    char target;
    Box box;
} Entry;
typedef struct {
    Entry entries[CAP];
    int count;
    bool missed[TARGETS]; /* in frame order */
} Trace;

extern const Frame frame;
double iou(Box a, Box b);
/* Targets use one-character suffixes, e.g. "12" for g1 and g2. */
int replay(const Frame *f, double cutoff, bool top_only, bool agnostic,
           const char *required, Trace *out);

#endif
