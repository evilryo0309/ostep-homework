#define _GNU_SOURCE
#include <sys/syscall.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

// Loaded with LD_PRELOAD: every read of the wall clock is one hour earlier than the last.
static long reads = 0;

static long earlier(void)
{
    return 2000000000 - 3600 * reads++;
}

int gettimeofday(struct timeval *restrict tv, void *restrict tz)
{
    (void)tz;
    tv->tv_sec = earlier();
    tv->tv_usec = 0;
    return 0;
}

int clock_gettime(clockid_t clock, struct timespec *time)
{
    if (clock != CLOCK_REALTIME)
        return syscall(SYS_clock_gettime, clock, time);
    time->tv_sec = earlier();
    time->tv_nsec = 0;
    return 0;
}
