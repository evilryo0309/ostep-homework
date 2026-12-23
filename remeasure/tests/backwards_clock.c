#define _GNU_SOURCE
#include <sys/time.h>
#include <time.h>

// Loaded with LD_PRELOAD: every read of the wall clock is one hour earlier than the last.
static long reads = 0;

int gettimeofday(struct timeval *restrict tv, void *restrict tz)
{
    (void)tz;
    tv->tv_sec = 2000000000 - 3600 * reads++;
    tv->tv_usec = 0;
    return 0;
}
