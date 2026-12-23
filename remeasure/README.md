# Measuring the homework again

The first answers came from single runs, with a clock that can jump and without a baseline. This folder holds two full sets of new measurements and the code that made them.

```bash
make -C remeasure test     # check the recorded data, the graphs and the code
make -C remeasure graphs   # draw graphs/*.png and results.md again from data/
```

Both work on Linux. They need Python 3 with its `venv` module, and they install matplotlib in `remeasure/.venv`. `test` also needs gcc.

## What the new data says

| Question | Old claim | New result |
| --- | --- | --- |
| [TLB size, question 4](../vm-tlbs/hw/questions.md) | The TLB limits are 8 and 256 pages | The old jump is a full set of the L1 data cache, after 12 pages. The TLB limits are near 96 and 2,048 pages |
| [Timers, question 1](../threads-locks-usage/hw/questions.md) | `gettimeofday()` pays for a system call, `rdtsc` counts CPU cycles | Neither is true |
| [Mutex counter, question 2](../threads-locks-usage/hw/questions.md) | More threads than CPUs make it much slower | One increment costs the same or less |
| [Approximate counter, question 3](../threads-locks-usage/hw/questions.md) | The time left at a high threshold is the cost of the loop | It is false sharing. Padding makes the counter 6 to 9 times faster with 8 threads |
| [Checksums, questions 3 and 4](../file-integrity/hw/questions-2.md) | Fletcher is 6 to 8 times slower than XOR, because of division | 9 to 10 times without the reading, and there is no division |
| [LRU and RAND, question 4](../vm-beyondphys-policy/hw/questions.md) | LRU is much better | Not with 10 pages. It is with 40 |
| [Pages for `ls`, question 5](../vm-beyondphys-policy/hw/questions.md) | 50 to 100 pages for 95% | 8 pages |
| [Event server, question 6](../threads-events/hw/questions.md) | The small file is served instantly | It takes 10 ms, and a 1 MiB file takes more than 10 s |

The answers on the linked list and the hash table hold. [results.md](./results.md) has every median of both runs.

## How it was measured

* Every program reads `CLOCK_MONOTONIC`, which cannot go back.
* Each round measures every configuration once, in a new random order. A busy moment on the machine then hits all configurations, not all repeats of one.
* The answers use the median. The graphs also show the middle half of the repeats.
* `data/run-1` and `data/run-2` hold every single result, with its round and the load of the machine at that moment. `machine.json` names the CPU, the caches, the kernel and the compiler.

The machine is an Intel Core Ultra 9 185H laptop. Linux runs on it in a WSL 2 virtual machine with 8 CPUs. Other programs ran at the same time, and run 1 was slower and noisier than run 2. So compare the numbers inside one run, not between runs. The virtual machine can also move between fast and slow cores.

`make -C remeasure measure RUN=run-3` measures again, in about 10 minutes. The graphs and the tests read only runs 1 and 2.

Not measured again: `mem.c`, because it fills the memory until the machine swaps, and the answers that only use the simulators of the book.
