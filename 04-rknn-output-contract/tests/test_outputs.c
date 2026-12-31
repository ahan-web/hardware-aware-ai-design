#include "outputs.h"
#include <assert.h>
#include <math.h>
#include <stddef.h>

int main(void)
{
    Report r;
    assert(inspect(&split,&reference,.70,&r) == OK);
    assert(!r.zeros && r.decoded.scores[0] == .87109375 && !r.box_error);
    assert(fabs(r.score_error-.00140625) < 1e-12 && !r.flips[0] && !r.flips[1]);
    assert(inspect(&split,&reference,.73046875,&r) == MISMATCH);
    assert(!r.flips[0] && r.flips[1] == 1 && r.score_error < .003);
    assert(inspect(&packed,&reference,.70,&r) == MISMATCH);
    assert(r.zeros == 4 && r.score_error == .87 && !r.box_error);
    assert(r.flips[0] == 1 && r.flips[1] == 1);
    assert(inspect(&floating,&reference,.70,&r) == OK);
    assert(!r.zeros && r.score_error > 0 && r.score_error < 2e-8);
    Request q = floating;
    q.dequantize = true;
    assert(inspect(&q,&reference,.70,&r) == DECODER);
    q = split;
    q.buffers[0] = split.buffers[1];
    q.buffers[1] = split.buffers[0];
    assert(inspect(&q,&reference,.70,&r) == METADATA);
    q = split;
    q.buffers[1].meta.rows = 1;
    q.buffers[1].meta.cols = 4;
    assert(inspect(&q,&reference,.70,&r) == METADATA);
    q = split;
    q.buffers[1].meta.dtype = FLOAT32;
    assert(inspect(&q,&reference,.70,&r) == METADATA);
    q = split;
    q.buffers[1].meta.scale = .5;
    assert(inspect(&q,&reference,.70,&r) == METADATA);
    q = split;
    q.buffers[1].meta.zero = 0;
    assert(inspect(&q,&reference,.70,&r) == METADATA);
    q = split;
    --q.buffers[0].count;
    assert(inspect(&q,&reference,.70,&r) == LENGTH);
    q = split;
    q.buffers[1].codes[0] = 128;
    assert(inspect(&q,&reference,.70,&r) == BAD_VALUE);
    q.buffers[1].codes[0] = 127;
    Values ref = reference;
    ref.scores[0] = 1;
    assert(inspect(&q,&ref,.70,&r) == MISMATCH && r.score_error == 1.0/256);
    ref = reference;
    ++ref.boxes[0];
    assert(inspect(&split,&ref,.70,&r) == OK && r.box_error == 1);
    assert(inspect(NULL,&reference,.70,&r) == INCOMPLETE);
    assert(inspect(&split,NULL,.70,&r) == INCOMPLETE);
    return 0;
}
