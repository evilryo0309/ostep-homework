#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define PAGE_SIZE 4096
#define LINE_SIZE 64
#define LINES_PER_PAGE (PAGE_SIZE / LINE_SIZE)

// Update one integer per page, always at the same offset inside the page.
// Every page then needs the same set of the L1 data cache.
static void touch_same(volatile int *a, int num_pages)
{
    int jump = PAGE_SIZE / sizeof(int);
    for (int i = 0; i < num_pages * jump; i += jump)
        a[i] += 1;
}

// Update one integer per page, one cache line further on in each page.
// The TLB sees the same pages as above, but the L1 data cache spreads the lines over all its sets.
static void touch_spread(volatile int *a, int num_pages)
{
    int jump = PAGE_SIZE / sizeof(int);
    for (int page = 0; page < num_pages; page++)
    {
        int line = (page + page / LINES_PER_PAGE) % LINES_PER_PAGE;
        a[page * jump + line * (int)(LINE_SIZE / sizeof(int))] += 1;
    }
}

int main(int argc, char *argv[])
{
    // 1. The program expects the number of pages to touch, the number of tests to perform, and optionally the layout: "same" (default) or "spread".
    const char *layout = argc == 4 ? argv[3] : "same";
    int spread = strcmp(layout, "spread") == 0;
    if (argc < 3 || argc > 4 || (!spread && strcmp(layout, "same") != 0))
    {
        fprintf(stderr, "Usage: %s <pages> <num of tests> [same|spread]\n", argv[0]);
        return 1;
    }

    // 2. Parse the command-line arguments to get the TLB size and the number of tests.
    int num_pages = atoi(argv[1]);
    int num_tests = atoi(argv[2]);

    volatile int *large_ary = malloc(num_pages * PAGE_SIZE); // Allocate a large array to test TLB behavior
    if (large_ary == NULL)
    {
        fprintf(stderr, "Failed to allocate memory\n");
        return 1;
    }

    // 3. Warm up the TLB by accessing each page in the array before starting the timer. This ensures that the pages are loaded into memory and the TLB is populated with the relevant entries.
    void (*touch)(volatile int *, int) = spread ? touch_spread : touch_same;
    touch(large_ary, num_pages);

    // 4. Ready for stopwatching the TLB behavior. The program should access a large array (e.g., 10 times the size of the TLB) and measure the time taken to access each page in the array.
    struct timespec start, end;
    clock_gettime(CLOCK_MONOTONIC, &start); // Start the timer

    for (int i = 0; i < num_tests; i++)
        touch(large_ary, num_pages);

    clock_gettime(CLOCK_MONOTONIC, &end); // Stop the timer

    // 5. Calculate the elapsed time
    long seconds = end.tv_sec - start.tv_sec;
    long nanoseconds = end.tv_nsec - start.tv_nsec;
    double total_seconds = seconds + nanoseconds * 1e-9;

    // 6. Calculate the total number of accesses
    long long total_accesses = (long long)num_tests * num_pages;

    // 7. Calculate the average time per access(ns)
    double time_per_access_ns = (total_seconds * 1e9) / total_accesses;

    // 8. Format the output as specified: page number, average access time in nanoseconds
    // Note: The page number is not explicitly calculated here, but the num_pages variable represents the size of the TLB in terms of the number of pages. The average access time is printed in nanoseconds.
    printf("%d, %f\n", num_pages, time_per_access_ns);

    free((void *)large_ary);
    return 0;
}