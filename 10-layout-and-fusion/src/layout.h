#ifndef LAYOUT_H
#define LAYOUT_H

#include <stdint.h>
#include <stddef.h>

enum mode { SPLIT, STAGED, DIRECT, OPAQUE, WRONG };
enum { MATCH, MISMATCH, INVALID, UNKNOWN };
enum { CAPACITY = 32 };
typedef struct {
    const char *label;
    int64_t output[CAPACITY], reference[CAPACITY];
    size_t writes; /* meaningful only on MATCH */
} Trace;

int trace(const int32_t *a, size_t na, const int32_t *b, size_t nb,
          enum mode mode, Trace *out);
#endif
