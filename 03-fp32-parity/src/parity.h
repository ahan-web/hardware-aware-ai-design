#ifndef PARITY_H
#define PARITY_H
#include <stdbool.h>

typedef struct {
    float box[3][4], features[3][2][3], weights[3], pad[2], scale;
    bool silu, regroup;
} Graph;

enum { INPUT=1, WEIGHT=2, ACTIVATION=4, RAW=8, RESTORED=16, SCORE=32,
       RANK=64, NMS=128, OPERATING=256, INVALID=512 };
typedef struct { int count, index[3], cls[3]; } Selection;
typedef struct {
    float score[3][2], raw[3][4], box[3][4];
    Selection ranked, kept, operating;
} Output;
typedef struct {
    Output ref, candidate;
    double raw_error, box_error, score_error;
    unsigned failures;
} Comparison;

extern const Graph saved;
Comparison compare(const Graph *ref, const Graph *candidate, double score_limit);
#endif
