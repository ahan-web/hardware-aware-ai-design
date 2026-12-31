#ifndef TILES_H
#define TILES_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    const char *id, *scene, *source;
    enum { TRAIN, EVAL } split;
    const char *tiles, *replace;
    unsigned reviewed; /* low bit A, next bit B */
    uint32_t flips[2];
} Scene;
typedef struct { double w[2][26]; } Model;
typedef struct { const char *id; double score[2][2]; } Prediction;
typedef struct { int reviewed, positives, tp, fp, fn; double ap; } Metrics;

extern const Scene manifest[18];
extern const Model initial;
const char *audit(const Scene rows[18]);
Model fit(const Scene rows[18], bool remix);
void predict(const Scene eval[10], const Model *model, Prediction out[10]);
bool evaluate(const Scene eval[10], const Prediction pred[10], int cls, Metrics *out);
#endif
