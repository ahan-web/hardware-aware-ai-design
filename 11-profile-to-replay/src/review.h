#ifndef REVIEW_H
#define REVIEW_H

#include <stdbool.h>
#include <stdint.h>

enum { PREPARE, MIX, SELECT, STAGES };
enum { EVEN, BURST, LOADS };
enum { AB, BA, ORDERS };
enum { FRAMES = 2, PAIRS = LOADS * ORDERS };
enum { REVIEW, REJECT, INVALID, PENDING };
enum { OUTPUT = 1, DEADLINE = 2 };

typedef struct { char id; int32_t result, ticks; } Row;
typedef struct { int load, order; Row a[FRAMES], b[FRAMES]; } Pair;
typedef struct {
    int32_t profile[STAGES];
    int target;
    int32_t limit, minimum;
    char ids[LOADS][FRAMES];
    int count;
    Pair pairs[PAIRS];
} Replay;

typedef struct {
    bool present, shortfall;
    int64_t saved;
    unsigned faults[FRAMES];
} Finding;
typedef struct { Finding pair[LOADS][ORDERS]; } Report;

extern const Replay example;
int review(const Replay *plan, Report *out);
#endif
