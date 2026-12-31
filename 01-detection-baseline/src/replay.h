#ifndef REPLAY_H
#define REPLAY_H

#include <stdbool.h>
#include <stdint.h>

typedef struct { double x, y, right, bottom; } Box;
typedef struct { double sx, sy; int left, top; } Geometry;
typedef struct { char id; Box box; double score[2]; } Proposal;
typedef struct { bool reviewed; int n; Box truth[3]; } Labels;
typedef struct {
    int stride;
    double cutoff, suppression;
    Proposal proposals[3];
    Labels labels[2];
} Frame;
typedef struct { char id; int cls; Box box; double score; } Detection;
typedef struct {
    int n;
    Detection kept[6];
    struct { int tp, fp, fn; bool known; } counts[2];
} Result;

enum Fault { NONE, CHANNELS, PADDING };
extern const Frame grid;
Geometry geometry(int width, int height);
Box transform(Box b, Geometry g, bool inverse);
const char *replay(const Frame *frame, bool multi, enum Fault fault, bool trace, Result *out);

#endif
