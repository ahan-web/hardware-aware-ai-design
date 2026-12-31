#ifndef PATHS_H
#define PATHS_H

#include <stdint.h>
#include <stddef.h>

enum load { OPEN, STEADY, SPARSE };
enum path { PACKED, DIRECT };
enum { REVIEW, KEEP, PENDING, INVALID };
enum { WIDTH = 3, HEIGHT = 3, STRIDE = 5, SAMPLES = 20, RUNS = 12 };
typedef struct {
    char tile;
    uint8_t packed[WIDTH * HEIGHT], direct[STRIDE * HEIGHT];
    size_t packed_size, direct_size;
} Frame;
typedef struct {
    int load, pair, path, order;
    const char *model, *inputs;
    int32_t window_ms, completions;
    int count;
    double latency_ms[SAMPLES];
} Run;
typedef struct {
    Frame frames[2];
    Run runs[RUNS];
    size_t count;
} Trial;
typedef struct {
    int bad_frame, bad_row; /* -1 if there was no byte mismatch */
    double fps[2], p95_ms[2];
} Result;

extern const Trial trial;
int evaluate(const Trial *data, int schedule, size_t pitch, Result *out);

#endif
