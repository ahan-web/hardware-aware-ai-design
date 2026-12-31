#include "lifetime.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

const Profile baseline = {
    {{"input", 'A',0,3,320,GRAPH}, {"view", 'A',1,3,160,GRAPH},
     {"bridge",'B',2,5,256,GRAPH}, {"tail", 'C',4,6,352,GRAPH}},
    {{'A',0,4,384,MAIN,MAPPING,true}, {'B',1,7,256,MAIN,MAPPING,true},
     {'C',3,8,384,MAIN,MAPPING,true}},
    4,3
};

static uint64_t maximum(uint64_t a, uint64_t b)
{
    return a > b ? a : b;
}

enum Status summarize(const Profile *p, Peaks *peaks)
{
    *peaks = (Peaks){0};
    int nt = p->tensors_used, nb = p->blocks_used;
    if (nt < 0 || nt > 4 || nb < 0 || nb > 4) return BAD_COUNT;
    if (!nt || !nb) return MISSING;
    for (int i = 0; i < nb; ++i) {
        Block b = p->blocks[i];
        if (!b.id || !b.has_release) return MISSING;
        for (int j = 0; j < i; ++j)
            if (b.id == p->blocks[j].id) return DUPLICATE_BLOCK;
        if (b.evidence == RESERVATION) return RESERVED;
        if (b.evidence != MAPPING || (b.pool != MAIN && b.pool != FAST)) return MISSING;
        if (b.begin >= b.release) return BAD_INTERVAL;
        if (!b.capacity) return BAD_SIZE;
    }

    int owner[4];
    for (int i = 0; i < nt; ++i) {
        Tensor t = p->tensors[i];
        if (!t.name || !*t.name || t.evidence != GRAPH) return MISSING;
        for (int j = 0; j < i; ++j)
            if (!strcmp(t.name,p->tensors[j].name)) return DUPLICATE_TENSOR;
        int k = 0;
        while (k < nb && p->blocks[k].id != t.block) ++k;
        if (k == nb) return MISSING;
        Block b = p->blocks[k];
        if (t.created < b.begin || t.last < t.created || t.last >= b.release)
            return BAD_INTERVAL;
        if (!t.bytes || t.bytes > b.capacity) return BAD_SIZE;
        owner[i] = k;
    }

    /* A peak can increase only at creation or mapping. Include idle mappings. */
    for (int i = 0; i < nt+nb; ++i) {
        int32_t step = i < nt ? p->tensors[i].created : p->blocks[i-nt].begin;
        bool live[4] = {false};
        Peaks now = {0};
        for (int j = 0; j < nt; ++j) {
            Tensor t = p->tensors[j];
            if (t.created <= step && step <= t.last) {
                now.logical += t.bytes;
                live[owner[j]] = true;
            }
        }
        for (int j = 0; j < nb; ++j) {
            Block b = p->blocks[j];
            if (live[j]) now.live_capacity += b.capacity;
            if (b.begin <= step && step < b.release) {
                now.allocated += b.capacity;
                if (b.pool == FAST) now.fast += b.capacity;
            }
        }
        peaks->logical = maximum(peaks->logical,now.logical);
        peaks->live_capacity = maximum(peaks->live_capacity,now.live_capacity);
        peaks->allocated = maximum(peaks->allocated,now.allocated);
        peaks->fast = maximum(peaks->fast,now.fast);
    }
    return OK;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1],"--fault"))) return 2;
    const char *names[] = {"off","early","late"};
    for (int i = 0; i < 3; ++i) {
        Profile p = baseline;
        if (i) p.blocks[i == 1 ? 0 : 2].pool = FAST;
        if (argc == 2) {
            p.blocks[0].pool = FAST;
            p.blocks[p.blocks_used++] = p.blocks[0];
        }
        Peaks r;
        enum Status status = summarize(&p,&r);
        if (status == DUPLICATE_BLOCK) { puts("duplicate allocation would double count storage"); return 1; }
        if (status != OK) { puts("invalid or incomplete mapping"); return 1; }
        printf("%s bytes logical=%" PRIu64 " live_capacity=%" PRIu64
               " allocated=%" PRIu64 " fast=%" PRIu64 " fast_ids=[",
               names[i],r.logical,r.live_capacity,r.allocated,r.fast);
        for (int j = 0; j < p.blocks_used; ++j)
            if (p.blocks[j].pool == FAST) printf("%c",p.blocks[j].id);
        puts("] transfer_bytes=NA");
    }
    return 0;
}
#endif
