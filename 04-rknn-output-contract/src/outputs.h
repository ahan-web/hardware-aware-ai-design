#ifndef OUTPUTS_H
#define OUTPUTS_H
#include <stdbool.h>
#include <stdint.h>

enum Layout { SPLIT, PACKED, FLOATING };
enum Status { OK, INCOMPLETE, METADATA, LENGTH, DECODER, BAD_VALUE, MISMATCH };
typedef struct {
    enum { BOXES, SCORES, ROWS } name;
    int rows, cols;
    enum { INT8_CODE, FLOAT32 } dtype;
    double scale;
    int zero;
} Spec;

/* Widen codes for validation before treating them as signed eight-bit values. */
typedef struct {
    Spec meta;
    int count;
    int16_t codes[12];
    float real[12];
} Buffer;
typedef struct {
    enum Layout layout;
    int count;
    Buffer buffers[2];
    bool dequantize;
} Request;
typedef struct { double boxes[8], scores[4]; } Values;
typedef struct {
    Values decoded;
    int zeros, flips[2];
    double box_error, score_error;
} Report;

extern const Request split, packed, floating;
extern const Values reference;
enum Status inspect(const Request *request, const Values *ref, double threshold, Report *out);
#endif
