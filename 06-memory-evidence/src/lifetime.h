#ifndef LIFETIME_H
#define LIFETIME_H
#include <stdbool.h>
#include <stdint.h>

enum Evidence { GRAPH, MAPPING, RESERVATION };
enum Pool { MAIN, FAST };
typedef struct {
    const char *name;
    char block;
    int32_t created, last;
    uint32_t bytes;
    enum Evidence evidence;
} Tensor;
typedef struct {
    char id;
    int32_t begin, release;
    uint32_t capacity;
    enum Pool pool;
    enum Evidence evidence;
    bool has_release;
} Block;

typedef struct {
    Tensor tensors[4];
    Block blocks[4];
    int tensors_used, blocks_used;
} Profile;
typedef struct { uint64_t logical, live_capacity, allocated, fast; } Peaks;
enum Status { OK, MISSING, RESERVED, DUPLICATE_BLOCK, DUPLICATE_TENSOR,
              BAD_INTERVAL, BAD_SIZE, BAD_COUNT };
extern const Profile baseline;
enum Status summarize(const Profile *p, Peaks *peaks);
#endif
