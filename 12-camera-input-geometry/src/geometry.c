#include "geometry.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static bool valid(Size s)
{
    return s.w > 0 && s.h > 0 && s.w <= SIDE && s.h <= SIDE;
}

/* Round nonnegative dimensions to nearest, with even ties. */
static int dimension(double value)
{
    int n = (int)value;
    double fraction = value - n;
    return n + (fraction > .5 || (fraction == .5 && n % 2));
}

bool fit(Size source, Size canvas, Fit *out)
{
    if (!out || !valid(source) || !valid(canvas)) return false;
    double scale = fmin((double)canvas.w / source.w, (double)canvas.h / source.h);
    Size s = {dimension(source.w * scale), dimension(source.h * scale)};
    if (!valid(s) || s.w > canvas.w || s.h > canvas.h) return false;
    *out = (Fit){s, (canvas.w - s.w) / 2, (canvas.h - s.h) / 2};
    return true;
}

void orient(const Image *in, bool horizontal, bool vertical, Image *out)
{
    Size s = in->size;
    out->size = s;
    for (int y = 0; y < s.h; ++y)
        for (int x = 0; x < s.w; ++x)
            out->pixel[y][x] = in->pixel[vertical ? s.h-1-y : y][horizontal ? s.w-1-x : x];
}

Box half_turn(Box b, Size source)
{
    /* An exclusive box edge can equal the image width or height. */
    return (Box){{source.w - b.edge[2], source.h - b.edge[3],
                  source.w - b.edge[0], source.h - b.edge[1]}};
}

Box project(Box b, Size source, Fit f, bool inverse)
{
    double scale[] = {(double)f.content.w / source.w, (double)f.content.h / source.h};
    for (int i = 0; i < 4; ++i) {
        int pad = i % 2 ? f.top : f.left;
        double k = scale[i % 2];
        b.edge[i] = inverse ? (b.edge[i] - pad) / k : b.edge[i] * k + pad;
    }
    return b;
}

typedef struct { int lo, hi; double weight; } Sample;

static Sample center(int i, int from, int to)
{
    double x = (i + .5) * from / to - .5;
    x = fmin(from - 1, fmax(0, x));
    int lo = (int)x;
    return (Sample){lo, lo + 1 < from ? lo + 1 : lo, x - lo};
}

static double interpolate(double a, double b, double weight)
{
    return a + (b - a) * weight;
}

static void resize(const Image *in, Size canvas, Fit f, Image *out)
{
    *out = (Image){.size = canvas};
    for (int y = 0; y < f.content.h; ++y) {
        Sample v = center(y, in->size.h, f.content.h);
        const double *a = in->pixel[v.lo], *b = in->pixel[v.hi];
        for (int x = 0; x < f.content.w; ++x) {
            Sample u = center(x, in->size.w, f.content.w);
            double top = interpolate(a[u.lo], a[u.hi], u.weight);
            double bottom = interpolate(b[u.lo], b[u.hi], u.weight);
            out->pixel[y + f.top][x + f.left] = interpolate(top, bottom, v.weight);
        }
    }
}

int experiment(bool wrong_inverse, Experiment *out)
{
    if (!out) return 2;
    const Size source = {24,12}, display = {12,9}, canvas = {16,16};
    const Box box = {{3,3,9,9}};
    Image pixels = {.size = source}, screen;
    for (int y = 0; y < source.h; ++y)
        for (int x = 0; x < source.w; ++x)
            if (x >= box.edge[0] && x < box.edge[2] && y >= box.edge[1] && y < box.edge[3])
                pixels.pixel[y][x] = 240;
    pixels.pixel[0][0] = 40;
    pixels.pixel[0][source.w-1] = 80;
    pixels.pixel[source.h-1][0] = 120;
    pixels.pixel[source.h-1][source.w-1] = 160;

    orient(&pixels, true, true, &out->captured);
    orient(&out->captured, true, true, &out->preview);
    out->rotated = half_turn(box, source);
    if (!fit(display, canvas, &out->via) || !fit(source, canvas, &out->direct)) return 2;
    resize(&pixels, display, (Fit){display,0,0}, &screen);
    resize(&screen, canvas, out->via, &out->twice);
    resize(&pixels, canvas, out->via, &out->once);
    resize(&out->captured, canvas, out->direct, &out->turned);
    resize(&out->preview, canvas, out->direct, &out->upright);

    out->tall = project(box, source, out->via, false);
    out->square = project(box, source, out->direct, false);
    out->back = project(out->tall, source, wrong_inverse ? out->direct : out->via, true);
    out->restored = project(out->square, source, out->direct, true);
    for (int i = 0; i < 4; ++i)
        if (fabs(out->back.edge[i] - box.edge[i]) > 1e-9 ||
            fabs(out->restored.edge[i] - box.edge[i]) > 1e-9) return 1;
    return 0;
}

#ifndef LAB_NO_MAIN
static void show(const char *name, Box b)
{
    printf("%s [%g, %g, %g, %g]\n", name, b.edge[0], b.edge[1], b.edge[2], b.edge[3]);
}

static void marks(const char *name, const Image *image)
{
    int x = image->size.w - 1, y = image->size.h - 1;
    printf("%s %g %g %g %g\n", name, image->pixel[0][0], image->pixel[0][x],
           image->pixel[y][0], image->pixel[y][x]);
}

int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--fault"))) return 2;
    Experiment e;
    int status = experiment(argc == 2, &e);
    if (status == 2) return status;
    marks("preview", &e.preview);
    marks("model source", &e.captured);
    show("half-turn box", e.rotated);
    show("via display", e.tall);
    show("back", e.back);
    show("preserve", e.square);
    show("back", e.restored);
    printf("pixel (2,5) twice %.4f once %.4f\n", e.twice.pixel[5][2], e.once.pixel[5][2]);
    bool equal = true;
    for (int y = 0; y < e.turned.size.h; ++y)
        for (int x = 0; x < e.turned.size.w; ++x)
            if (e.turned.pixel[y][x] != e.upright.pixel[y][x]) equal = false;
    printf("rotated and upright model pixels identical? %s\n", equal ? "yes" : "no");
    if (status) puts("inverse transform mismatch");
    return status;
}
#endif
