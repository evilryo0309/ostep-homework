#include <malloc.h>
#include <stdio.h>
#include <unistd.h>

// Loaded with LD_PRELOAD: free() lists the words that are not zero in every large block.
void free(void *block)
{
    size_t bytes = block ? malloc_usable_size(block) : 0;
    if (bytes < 64 * 4096)
        return;
    const int *words = block;
    for (size_t i = 0; i < bytes / sizeof(int); i++)
        if (words[i] != 0)
            dprintf(STDOUT_FILENO, "touched page %zu line %zu\n", i / 1024, i % 1024 / 16);
}
