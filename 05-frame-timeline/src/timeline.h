#ifndef TIMELINE_H
#define TIMELINE_H
#include <stdint.h>
#include <stdbool.h>

enum Event { RESERVE, CAMERA, FETCH, SUBMIT, COLLECT, DONE, DISPLAY, RECEIVE, EVENTS };
enum { FRAMES = 31, FPS = 15, SECONDS = 2 };
#define MISSING INT32_MIN

typedef struct { int id; int32_t ms[EVENTS]; } Frame;
typedef struct {
    Frame rows[FRAMES];
    int count;
    int32_t offset_ms, deadline_ms;
} Trace;
enum Issue { CLOCK=1, PARTIAL=2, DUPLICATE=4, REVERSE=8, ABSENT=16,
             IDS=32, SHORT=64, LATE=128, INVALID=256 };
typedef struct {
    unsigned issues;
    int id, late_id, arrivals, completed, both, bins[SECONDS], displays, receipts;
    int incoming[FRAMES], outgoing[FRAMES], n_in, n_out;
    int samples;
    int64_t reserve_p95, camera_p95, late_ms;
    enum Event event;
} Report;
Trace schedule(void);
bool delay_fetch(Frame *f, int32_t delay_ms);
Report audit(const Trace *trace);
#endif
