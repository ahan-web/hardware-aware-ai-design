#ifndef GEOMETRY_H
#define GEOMETRY_H

#include <stdbool.h>

enum { SIDE = 24 };
typedef struct { int w, h; } Size;
typedef struct { Size content; int left, top; } Fit;
typedef struct { double edge[4]; } Box;
typedef struct { Size size; double pixel[SIDE][SIDE]; } Image;
typedef struct {
    Image captured, preview, twice, once, turned, upright;
    Fit via, direct;
    Box rotated, tall, square, back, restored;
} Experiment;

/* Helpers operate on valid image extents and non-overlapping buffers. */
bool fit(Size source, Size canvas, Fit *out);
void orient(const Image *in, bool horizontal, bool vertical, Image *out);
Box half_turn(Box b, Size source);
Box project(Box b, Size source, Fit fit, bool inverse);
int experiment(bool wrong_inverse, Experiment *out);

#endif
