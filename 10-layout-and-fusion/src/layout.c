#include "layout.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

static int64_t mix(int32_t x, int32_t y)
{
    return INT64_C(2) * x + y;
}

int trace(const int32_t *a, size_t na, const int32_t *b, size_t nb,
          enum mode mode, Trace *out)
{
    if (!a || !b || !out || na == 0 || na != nb || na > CAPACITY ||
        mode < SPLIT || mode > WRONG) return INVALID;
    out->label = mode == SPLIT ? "pack + mix" : "mix";
    for (size_t i = 0; i < na; ++i)
        out->reference[i] = INT64_C(2) * a[i] + b[i];

    size_t count = 0;
    if (mode == DIRECT) {
        for (size_t i = 0; i < na; ++i)
            out->output[i] = mix(a[i], b[i]);
    } else {
        int32_t scratch[2 * CAPACITY];
        if (mode == WRONG) {
            /* Concatenation violates the adjacent-pair contract. */
            for (size_t i = 0; i < na; ++i) scratch[count++] = a[i];
            for (size_t i = 0; i < nb; ++i) scratch[count++] = b[i];
        } else {
            for (size_t i = 0; i < na; ++i) {
                scratch[count++] = a[i];
                scratch[count++] = b[i];
            }
        }
        for (size_t i = 0; i < na; ++i)
            out->output[i] = mix(scratch[2*i], scratch[2*i + 1]);
    }
    for (size_t i = 0; i < na; ++i)
        if (out->output[i] != out->reference[i]) return MISMATCH;
    if (mode == OPAQUE) return UNKNOWN;
    out->writes = count;
    return MATCH;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--fault"))) return INVALID;
    const int32_t a[] = {2,7,4}, b[] = {9,1,6};
    Trace t;
    int status = trace(a, 3, b, 3, argc == 2 ? WRONG : DIRECT, &t);
    if (status == INVALID) return status;
    printf("%s output", t.label);
    for (int i = 0; i < 3; ++i) printf(" %" PRId64, t.output[i]);
    if (status == MATCH) printf(", temporary elements written %zu\n", t.writes);
    else puts(", mismatch against planar reference");
    return status;
}
#endif
