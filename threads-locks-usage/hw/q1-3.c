#include <stdio.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
#include <x86intrin.h>

#define CALLS 1000000

static double monotonic_ns(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

static long long read_gettimeofday(void)
{
    struct timeval t;
    gettimeofday(&t, NULL);
    return t.tv_sec * 1000000LL + t.tv_usec;
}

static long long read_clock_gettime(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static long long read_rdtsc(void)
{
    return __rdtsc();
}

// A real system call, for comparison: it enters the kernel and returns at once.
static long long read_syscall(void)
{
    return read(0, NULL, 0);
}

// Print what one call costs and the smallest difference between two calls in a row that is not zero.
static void report(const char *name, const char *unit, long long (*timer)(void))
{
    double start = monotonic_ns();
    long long previous = timer(), step = 0;
    for (int i = 1; i < CALLS; i++)
    {
        long long now = timer();
        long long difference = now - previous;
        if (difference > 0 && (step == 0 || difference < step))
            step = difference;
        previous = now;
    }
    double cost = (monotonic_ns() - start) / CALLS;
    printf("%s, %.3f, %lld, %s\n", name, cost, step, unit);
}

int main(void)
{
    printf("timer, ns per call, smallest step, unit\n");
    report("gettimeofday", "us", read_gettimeofday);
    report("clock_gettime", "ns", read_clock_gettime);
    report("rdtsc", "ticks", read_rdtsc);
    report("read_syscall", "none", read_syscall);
    return 0;
}
