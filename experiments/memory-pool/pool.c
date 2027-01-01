#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { UNIT = 64, LIMIT = 4096, OUTPUT = 91 };
static unsigned char *arena;
static size_t capacity, used;
static int pending;

static long long now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(2);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static void record(const char *op, const char *id, size_t offset, size_t bytes,
                   long long ns) {
    printf("%s,%s,%zu,%zu,%d,%lld\n", op, id, offset, bytes, pending, ns);
}

/* Only the arena can supply payload storage. All owners pop in reverse order. */
static unsigned char *take(const char *id, size_t bytes) {
    long long start = now();
    size_t cost = (bytes + UNIT - 1) / UNIT * UNIT;
    if (cost > capacity - used) {
        record("fail", id, used, bytes, now() - start);
        return NULL;
    }
    unsigned char *p = arena + used;
    used += cost;
    memset(p, 0, cost);
    record("take", id, p - arena, bytes, now() - start);
    return p;
}

static void release(const char *id, unsigned char *p) {
    used = (size_t)(p - arena);
    record("free", id, used, 0, 0);
}

struct request {
    unsigned char *input, *temp, *work, *output;
};

static int batch(unsigned char *weights, int count, int seed) {
    struct request req[2] = {0};
    static const char *names[][4] = {{"in0","tmp0","work0","out0"},
                                     {"in1","tmp1","work1","out1"}};
    int ok = 1;
    for (int i = 0; i < count; i++) {
        struct request *r = &req[i];
        const char **n = names[i];
        pending++;
        if (!(r->input = take(n[0], 193)) || !(r->temp = take(n[1], 257)) ||
            !(r->work = take(n[2], 131)) || !(r->output = take(n[3], OUTPUT))) {
            ok = 0;
            break;
        }
        /* Two simultaneous views of the same temporary allocation. */
        record("view", n[1], 0, 160, 0);
        record("view", n[1], 64, 160, 0);
        for (int j = 0; j < 193; j++) r->input[j] = (unsigned char)(seed + i + j);
        for (int j = 0; j < 224; j++)
            r->temp[j] = (unsigned char)(r->input[j % 193] + weights[j % 173]);
        for (int j = 0; j < OUTPUT; j++)
            r->work[j] = r->temp[j] ^ r->temp[j + 64];
    }
    /* Hold all buffers through the last consumer, even after submission. */
    for (int i = pending - 1; i >= 0; i--) {
        struct request *r = &req[i];
        const char **n = names[i];
        if (r->output) {
            for (int j = 0; j < OUTPUT; j++) {
                r->output[j] = (unsigned char)(r->work[j] + r->temp[j + 64]);
                int a = (seed + i + j + 3) % 256, b = (a + 64) % 256;
                if (r->output[j] != (unsigned char)((a ^ b) + b)) exit(3);
            }
            record("checked", n[3], 0, OUTPUT, 0);
            record("end", n[1], 64, 160, 0);
            record("end", n[1], 0, 160, 0);
            release(n[3], r->output);
        }
        if (r->work) release(n[2], r->work);
        if (r->temp) release(n[1], r->temp);
        if (r->input) release(n[0], r->input);
        pending--;
    }
    return ok;
}

int main(int argc, char **argv) {
    char *end;
    if (argc != 2) return 2;
    capacity = strtoul(argv[1], &end, 10);
    if (*end || !capacity || capacity > LIMIT || capacity % UNIT) return 2;
    arena = aligned_alloc(UNIT, capacity);
    if (!arena || (uintptr_t)arena % UNIT) return 2;
    unsigned char *w = take("weights", 173);
    int ok = 0;
    if (w) {
        memset(w, 3, 173);
        ok = batch(w, 1, 1) && batch(w, 1, 17) && batch(w, 2, 33);
        release("weights", w);
    }
    free(arena);
    if (used || pending) return 3;
    return ok ? 0 : 1;
}
