#include "layout.h"
#include <assert.h>
#include <string.h>

int main(void)
{
    const int32_t a[] = {2,7,4}, b[] = {9,1,6};
    Trace t;
    for (int mode = SPLIT; mode <= OPAQUE; ++mode) {
        assert(trace(a, 3, b, 3, mode, &t) == (mode == OPAQUE ? UNKNOWN : MATCH));
        assert(!strcmp(t.label, mode == SPLIT ? "pack + mix" : "mix"));
        assert(t.output[0] == 13 && t.output[1] == 15 && t.output[2] == 14);
        if (mode != OPAQUE) assert(t.writes == (mode == DIRECT ? 0 : 6));
    }
    assert(trace(a, 3, b, 3, WRONG, &t) == MISMATCH);
    assert(t.output[0] == 11 && t.output[1] == 17 && t.output[2] == 8);
    const int32_t same[] = {3,3}, x[] = {-2}, y[] = {5};
    assert(trace(x, 1, y, 1, WRONG, &t) == MATCH && t.output[0] == 1);
    assert(trace(same, 2, same, 2, WRONG, &t) == MATCH && t.writes == 4);
    int32_t limits[CAPACITY] = {INT32_MIN, INT32_MAX};
    assert(trace(limits, CAPACITY, limits, CAPACITY, STAGED, &t) == MATCH);
    assert(t.output[0] == INT64_C(3) * INT32_MIN && t.output[1] == INT64_C(3) * INT32_MAX);
    assert(trace(a, 0, b, 0, DIRECT, &t) == INVALID);
    assert(trace(a, 3, b, 2, DIRECT, &t) == INVALID);
    assert(trace(a, CAPACITY+1, b, CAPACITY+1, DIRECT, &t) == INVALID);
    return 0;
}
