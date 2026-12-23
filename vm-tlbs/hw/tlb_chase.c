#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define PAGE_SIZE 4096
#define LINE_SIZE 64
#define LINES_PER_PAGE (PAGE_SIZE / LINE_SIZE)

// Where cache line i lives. "spread" puts one line in each page, "dense" packs 64 lines into each page.
// Both layouts use the same number of cache lines, so any extra cost of "spread" comes from the extra pages.
static size_t line_offset(int i, int spread)
{
    if (!spread)
        return (size_t)i * LINE_SIZE;
    int line = (i + i / LINES_PER_PAGE) % LINES_PER_PAGE;
    return (size_t)i * PAGE_SIZE + (size_t)line * LINE_SIZE;
}

// Follow a chain of pointers. Each load needs the result of the one before,
// so the CPU cannot hide a TLB miss by running several loads at once.
int main(int argc, char *argv[])
{
    int spread = argc == 4 && strcmp(argv[3], "spread") == 0;
    if (argc != 4 || (!spread && strcmp(argv[3], "dense") != 0))
    {
        fprintf(stderr, "Usage: %s <lines> <num of tests> <spread|dense>\n", argv[0]);
        return 1;
    }
    int num_lines = atoi(argv[1]);
    long total = (long)atoi(argv[2]) * num_lines;

    char *memory = aligned_alloc(PAGE_SIZE, (size_t)(num_lines + 1) * PAGE_SIZE);
    int *order = malloc(num_lines * sizeof(int));
    if (memory == NULL || order == NULL)
    {
        fprintf(stderr, "Failed to allocate memory\n");
        return 1;
    }

    // Visit the lines in a random order, so the prefetcher cannot guess the next one.
    for (int i = 0; i < num_lines; i++)
        order[i] = i;
    for (int i = num_lines - 1; i > 0; i--)
    {
        int j = rand() % (i + 1), swap = order[i];
        order[i] = order[j];
        order[j] = swap;
    }
    for (int i = 0; i < num_lines; i++)
        *(char **)(memory + line_offset(order[i], spread)) = memory + line_offset(order[(i + 1) % num_lines], spread);

    char *volatile *p = (char *volatile *)(memory + line_offset(order[0], spread));
    for (long i = 0; i < 3L * num_lines; i++)
        p = (char *volatile *)*p;

    struct timespec start, end;
    clock_gettime(CLOCK_MONOTONIC, &start);
    for (long i = 0; i < total; i++)
        p = (char *volatile *)*p;
    clock_gettime(CLOCK_MONOTONIC, &end);

    double elapsed_ns = (end.tv_sec - start.tv_sec) * 1e9 + (end.tv_nsec - start.tv_nsec);
    printf("%d, %f\n", num_lines, elapsed_ns / total);

    free(order);
    free(memory);
    return 0;
}
