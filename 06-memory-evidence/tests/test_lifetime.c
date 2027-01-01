#include "lifetime.h"
#include <assert.h>

int main(void)
{
    Profile p = baseline;
    Peaks r;
    assert(summarize(&p,&r) == OK && !r.fast);
    assert(r.logical == 736 && r.live_capacity == 640 && r.allocated == 1024);
    for (int i = 0; i <= 2; i += 2) {
        p = baseline;
        p.blocks[i].pool = FAST;
        assert(summarize(&p,&r) == OK && r.fast == 384);
        assert(r.logical == 736 && r.live_capacity == 640 && r.allocated == 1024);
    }
    p = baseline;
    p.blocks[0].pool = FAST;
    p.tensors[1] = p.tensors[--p.tensors_used];
    assert(summarize(&p,&r) == OK && r.logical == 608);
    assert(r.live_capacity == 640 && r.allocated == 1024);
    p = baseline;
    p.blocks[2].begin = 4;
    assert(summarize(&p,&r) == OK && r.allocated == 640);
    p = baseline;
    p.tensors[0].last = 4;
    assert(summarize(&p,&r) == BAD_INTERVAL);
    p = baseline;
    p.tensors[1].bytes = 385;
    assert(summarize(&p,&r) == BAD_SIZE);
    p = baseline;
    p.blocks[0].pool = FAST;
    p.blocks[0].evidence = RESERVATION;
    assert(summarize(&p,&r) == RESERVED);
    p.blocks[0].evidence = MAPPING;
    --p.blocks_used;
    assert(summarize(&p,&r) == MISSING);
    ++p.blocks_used;
    p.blocks[0].has_release = false;
    assert(summarize(&p,&r) == MISSING);
    p.blocks[0].has_release = true;
    p.blocks[p.blocks_used++] = p.blocks[0];
    assert(summarize(&p,&r) == DUPLICATE_BLOCK);
    p = baseline;
    p.tensors[0].name = p.tensors[1].name;
    assert(summarize(&p,&r) == DUPLICATE_TENSOR);
    p = baseline;
    p.blocks[0].capacity = 512;
    assert(summarize(&p,&r) == OK && r.logical == 736);
    assert(r.live_capacity == 768 && r.allocated == 1152);
    p.blocks[0].has_release = false;
    assert(summarize(&p,&r) == MISSING);
    p = baseline;
    p.blocks[0].capacity = UINT32_MAX;
    assert(summarize(&p,&r) == OK && r.allocated == (uint64_t)UINT32_MAX+640);
    return 0;
}
