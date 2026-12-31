#include "outputs.h"
#include <float.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

_Static_assert(FLT_RADIX == 2 && FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128,
               "requires binary32 float");

const Values reference = {{16,24,364,196,32,56,480,232}, {.87,.12,.19,.73}};
const Request split = {SPLIT,2,{
    {{BOXES,2,4,INT8_CODE,2,-128},8,{-120,-116,54,-30,-112,-100,112,-12},{0}},
    {{SCORES,2,2,INT8_CODE,1.0/256,-128},4,{95,-97,-79,59},{0}}
},true};
const Request packed = {PACKED,1,{
    {{ROWS,2,6,INT8_CODE,4,-128},12,{-124,-122,-37,-79,-128,-128,-120,-114,-8,-70,-128,-128},{0}}
},true};
const Request floating = {FLOATING,1,{
    {{ROWS,2,6,FLOAT32,0,0},12,{0},{16,24,364,196,.87f,.12f,32,56,480,232,.19f,.73f}}
},false};

/* Zero scale and offset denote absent parameters on a floating return. */
static enum Status decode(Spec expected, const Buffer *b, bool dequantize, Values *v)
{
    Spec m = b->meta;
    if (m.name != expected.name || m.rows != expected.rows || m.cols != expected.cols ||
        m.dtype != expected.dtype || m.scale != expected.scale || m.zero != expected.zero)
        return METADATA;
    if (b->count != m.rows * m.cols) return LENGTH;
    if (dequantize != (m.dtype == INT8_CODE)) return DECODER;

    for (int i = 0; i < b->count; ++i) {
        double value;
        if (dequantize) {
            int code = b->codes[i];
            if (code < -128 || code > 127) return BAD_VALUE;
            value = (code - m.zero) * m.scale;
        } else {
            value = b->real[i];
            if (!isfinite(value)) return BAD_VALUE;
        }
        int row = i / m.cols, col = i % m.cols;
        if (m.name == SCORES) v->scores[i] = value;
        else if (col < 4) v->boxes[4*row+col] = value;
        else v->scores[2*row+col-4] = value;
    }
    return OK;
}

enum Status inspect(const Request *q, const Values *ref, double threshold, Report *out)
{
    static const Spec contract[][2] = {
        [SPLIT] = {{BOXES,2,4,INT8_CODE,2,-128},{SCORES,2,2,INT8_CODE,1.0/256,-128}},
        [PACKED] = {{ROWS,2,6,INT8_CODE,4,-128}},
        [FLOATING] = {{ROWS,2,6,FLOAT32,0,0}}
    };
    *out = (Report){0};
    if (!q || !ref || (unsigned)q->layout > FLOATING) return INCOMPLETE;
    if (q->count != (q->layout == SPLIT ? 2 : 1)) return LENGTH;
    if (!isfinite(threshold)) return BAD_VALUE;
    for (int i = 0; i < q->count; ++i) {
        enum Status status = decode(contract[q->layout][i],&q->buffers[i],
                                    q->dequantize,&out->decoded);
        if (status != OK) return status;
    }
    for (int i = 0; i < 8; ++i) {
        if (!isfinite(ref->boxes[i])) return BAD_VALUE;
        out->box_error = fmax(out->box_error,fabs(ref->boxes[i]-out->decoded.boxes[i]));
    }
    for (int i = 0; i < 4; ++i) {
        double a = ref->scores[i], b = out->decoded.scores[i];
        if (!isfinite(a)) return BAD_VALUE;
        out->score_error = fmax(out->score_error,fabs(a-b));
        out->zeros += b == 0;
        out->flips[i%2] += (a >= threshold) != (b >= threshold);
    }
    if (out->box_error > 1 || out->score_error > .003 || out->flips[0] || out->flips[1])
        return MISMATCH;
    return OK;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1],"--fault"))) return 2;
    Report r;
    enum Status status = inspect(argc == 2 ? &packed : &split,&reference,.70,&r);
    if (status != OK && status != MISMATCH) { puts("invalid output contract"); return 1; }
    printf("scores");
    for (int i = 0; i < 4; ++i) printf(" %.10g",r.decoded.scores[i]);
    printf("\nzeros=%d max_box_error=%.8g max_score_error=%.8g flips(A,B)=%d,%d\n",
           r.zeros,r.box_error,r.score_error,r.flips[0],r.flips[1]);
    if (status == MISMATCH) puts("numeric or threshold mismatch");
    return status != OK;
}
#endif
