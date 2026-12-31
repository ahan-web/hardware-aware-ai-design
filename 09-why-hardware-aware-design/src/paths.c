#include "paths.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

#define MODEL_AND_INPUTS "tile-net", "tile-loop"
const Trial trial = {
    .frames = {
        {'a',{3,7,2,9,4,1,6,8,5},{3,7,2,90,91,9,4,1,92,93,6,8,5,94,95},9,15},
        {'b',{5,2,7,4,8,1,9,6,3},{5,2,7,80,81,4,8,1,82,83,9,6,3,84,85},9,15}
    },
    .runs = {
        {OPEN,1,PACKED,1,MODEL_AND_INPUTS,4000,138,0,{0}},
        {OPEN,1,DIRECT,2,MODEL_AND_INPUTS,4000,150,0,{0}},
        {OPEN,2,DIRECT,1,MODEL_AND_INPUTS,4000,154,0,{0}},
        {OPEN,2,PACKED,2,MODEL_AND_INPUTS,4000,142,0,{0}},
        {STEADY,1,PACKED,1,MODEL_AND_INPUTS,0,0,20,
         {40,42,46,47,51,43,48,46,43,49,57,42,46,44,48,45,42,50,47,48}},
        {STEADY,1,DIRECT,2,MODEL_AND_INPUTS,0,0,20,
         {36,38,42,43,47,39,44,42,39,45,53,38,42,40,44,41,38,46,43,44}},
        {STEADY,2,DIRECT,1,MODEL_AND_INPUTS,0,0,20,
         {38,40,44,45,49,41,46,44,41,47,55,40,44,42,46,43,40,48,45,46}},
        {STEADY,2,PACKED,2,MODEL_AND_INPUTS,0,0,20,
         {42,44,48,49,53,45,50,48,45,51,59,44,48,46,50,47,44,52,49,50}},
        {SPARSE,1,PACKED,1,MODEL_AND_INPUTS,0,0,20,
         {28,30,34,35,39,31,36,34,31,37,45,30,34,32,36,33,30,38,35,36}},
        {SPARSE,1,DIRECT,2,MODEL_AND_INPUTS,0,0,20,
         {36,38,42,43,47,39,44,42,39,45,53,38,42,40,44,41,38,46,43,44}},
        {SPARSE,2,DIRECT,1,MODEL_AND_INPUTS,0,0,20,
         {38,40,44,45,49,41,46,44,41,47,55,40,44,42,46,43,40,48,45,46}},
        {SPARSE,2,PACKED,2,MODEL_AND_INPUTS,0,0,20,
         {30,32,36,37,41,33,38,36,33,39,47,32,36,34,38,35,32,40,37,38}}
    },
    .count = RUNS
};
#undef MODEL_AND_INPUTS

static int paired(const Trial *data, int load, double mean[2])
{
    for (int pair = 1; pair <= 2; ++pair) {
        const Run *rows[2] = {NULL, NULL};
        for (size_t i = 0; i < data->count; ++i) {
            const Run *r = &data->runs[i];
            if (r->load != load || r->pair != pair) continue;
            if ((r->path != PACKED && r->path != DIRECT) || rows[r->path]) return INVALID;
            rows[r->path] = r;
        }
        if (!rows[PACKED] || !rows[DIRECT]) return PENDING;
        for (int path = PACKED; path <= DIRECT; ++path) {
            const Run *r = rows[path];
            if (r->order != (path == PACKED ? pair : 3 - pair) ||
                !r->model || strcmp(r->model, "tile-net") ||
                !r->inputs || strcmp(r->inputs, "tile-loop")) return INVALID;
            if (load == OPEN) {
                if (r->window_ms != 4000 || r->completions < 0) return INVALID;
                mean[path] += (r->completions * 1000. / r->window_ms) / 2;
            } else {
                /* Nearest rank 19 of 20 is the second largest, including ties. */
                if (r->count < 0 || r->count > SAMPLES) return INVALID;
                if (r->count != SAMPLES) return PENDING;
                double largest = 0, second = 0;
                for (int j = 0; j < SAMPLES; ++j) {
                    double ms = r->latency_ms[j];
                    if (!isfinite(ms) || ms <= 0) return INVALID;
                    if (ms >= largest) {
                        second = largest;
                        largest = ms;
                    } else if (ms > second) second = ms;
                }
                mean[path] += second / 2;
            }
        }
    }
    return REVIEW;
}

int evaluate(const Trial *data, int schedule, size_t pitch, Result *out)
{
    if (!data || !out) return INVALID;
    *out = (Result){.bad_frame = -1, .bad_row = -1};
    if (pitch < WIDTH || (schedule != STEADY && schedule != SPARSE)) return INVALID;
    for (int i = 0; i < 2; ++i) {
        const Frame *f = &data->frames[i];
        if (f->tile != "ab"[i] || f->packed_size != sizeof f->packed ||
            f->direct_size != sizeof f->direct) return PENDING;
        if (pitch > (f->direct_size - WIDTH) / (HEIGHT - 1)) return INVALID;
        for (int y = 0; y < HEIGHT; ++y) {
            if (memcmp(f->packed + y * WIDTH, f->direct + y * pitch, WIDTH)) {
                out->bad_frame = i;
                out->bad_row = y;
                return INVALID;
            }
        }
    }
    if (data->count > RUNS) return INVALID;
    for (size_t i = 0; i < data->count; ++i) {
        const Run *r = &data->runs[i];
        if (r->load < OPEN || r->load > SPARSE || r->pair < 1 || r->pair > 2)
            return INVALID;
    }
    int status = paired(data, OPEN, out->fps);
    if (!status) status = paired(data, schedule, out->p95_ms);
    if (status) return status;
    return out->fps[DIRECT] > out->fps[PACKED] && out->p95_ms[DIRECT] <= out->p95_ms[PACKED]
        ? REVIEW : KEEP;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--fault"))) return INVALID;
    int load = argc == 2 ? SPARSE : STEADY;
    Result r;
    int status = evaluate(&trial, load, STRIDE, &r);
    if (status == INVALID || status == PENDING) return status;
    printf("open fps %g -> %g, %s mean p95 %g -> %g ms\n",
           r.fps[PACKED], r.fps[DIRECT], load == STEADY ? "steady" : "sparse",
           r.p95_ms[PACKED], r.p95_ms[DIRECT]);
    if (status == REVIEW) puts("REVIEW direct");
    if (r.fps[DIRECT] <= r.fps[PACKED]) puts("KEEP packed: no throughput gain");
    if (r.p95_ms[DIRECT] > r.p95_ms[PACKED]) puts("KEEP packed: p95 regression");
    return status;
}
#endif
