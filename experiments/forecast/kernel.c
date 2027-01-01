#include <stdint.h>

/* Input and weights have zero-filled tails. Return all eight integer scores. */
void reduce_tile(const int8_t *x, const int8_t *w, int32_t *out) {
    for (int k = 0; k < 8; ++k) {
        int sum = 0;
        for (int p = 0; p < 128; ++p) {
            int dot = 0;
            for (int c = 0; c < STRIDE; ++c)
                dot += x[p * STRIDE + c] * w[k * STRIDE + c];
#if HEAD == 0
            sum += dot;
#elif HEAD == 1
            sum += dot > 0 ? dot : 0;
#elif HEAD == 2
            if (!p || dot > sum) sum = dot;
#else
#error Unsupported reduction
#endif
        }
        out[k] = sum;
    }
}
