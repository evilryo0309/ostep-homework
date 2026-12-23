# OSTEP homework by Ian Ho

These are my answers and programs for the homework in [Operating Systems: Three Easy Pieces](http://www.ostep.org), a free book by Remzi H. Arpaci-Dusseau and Andrea C. Arpaci-Dusseau. I worked through it from March to October 2026 and finished 33 of the 37 chapters that have homework.

For some chapters I ran the authors' simulators and explained what they showed. For others I wrote C programs and ran them on Linux.

## Start here

- [File tools](file-intro/hw) are my own small versions of `stat`, `ls`, `tail`, and `find`.
- [Checksum tools](file-integrity/hw) compute XOR, Fletcher, and CRC checksums, and find the damaged 4 KB block in a file.
- [Process programs](cpu-api/hw) try out `fork`, `exec`, `wait`, and `pipe` one question at a time.

## Chapters

The numbers are the book's chapter numbers. My work is in the `hw` folder of each chapter, except the semaphore programs, which sit beside the header they need.

### Virtualization

| Ch. | Topic | What I worked on | Answers and code |
|---|---|---|---|
| 4 | Processes | How waiting for I/O and switching rules change CPU use | [answers](cpu-intro/hw/questions.md) |
| 5 | Process API | Eight programs that use `fork`, `exec`, `wait`, and `pipe` | [code](cpu-api/hw) |
| 6 | Direct execution | Programs that time a system call and a context switch | [code](cpu-mechanisms/hw) |
| 7 | CPU scheduling | Response and turnaround time under FIFO, SJF, and round robin | [answers](cpu-sched/hw/questions.md) |
| 8 | Multi-level feedback queue | The chapter's examples rebuilt, and a job that games the scheduler | [answers](cpu-sched-mlfq/hw/questions.md) |
| 9 | Lottery scheduling | How fair the lottery is as jobs and time slices grow | [answers](cpu-sched-lottery/hw/questions.md) |
| 10 | Multi-CPU scheduling | Cache size, cache affinity, and one queue per CPU | [answers](cpu-sched-multi/hw/questions.md) |
| 13 | Address spaces | A program that holds memory, watched with `free` and `pmap` | [answers](vm-intro/hw/questions.md), [code](vm-intro/hw/memory-user.c) |
| 14 | Memory API | Memory bugs written on purpose and found with `gdb` and `valgrind`, and a growable vector | [answers](vm-api/hw/questions.md), [code](vm-api/hw) |
| 15 | Address translation | Base and bounds, and a script that plots how many addresses are valid | [answers](vm-mechanism/hw/questions.md), [code](vm-mechanism/hw/q5.py) |
| 16 | Segmentation | Translation with two segments and their limits | [answers](vm-segmentation/hw/questions.md) |
| 17 | Free space | Best, worst, and first fit, with and without merging free blocks | [answers](vm-freespace/hw/questions.md) |
| 18 | Paging | Page table size and address translation | [answers](vm-paging/hw/questions.md) |
| 19 | TLBs | A program and a script that time memory access as the number of pages grows | [answers](vm-tlbs/hw/questions.md), [code](vm-tlbs/hw/tlb.c) |
| 20 | Smaller page tables | Two-level page tables, walked step by step | [answers](vm-smalltables/hw/questions.md) |
| 21 | Swapping: mechanisms | `vmstat` while a program outgrows the machine's memory | [answers](vm-beyondphys/hw/questions.md) |
| 22 | Swapping: policies | FIFO, LRU, and other policies on made-up traces and on a trace of `ls` | [answers](vm-beyondphys-policy/hw/questions.md), [code](vm-beyondphys-policy/hw) |

### Concurrency

| Ch. | Topic | What I worked on | Answers and code |
|---|---|---|---|
| 26 | Threads | How thread switches change the value of a shared variable | [answers](threads-intro/hw/questions.md) |
| 27 | Thread API | Data races and deadlocks checked with `helgrind` | [answers](threads-api/hw/questions.md) |
| 28 | Locks | Flag, test-and-set, Peterson, and ticket locks in assembly | [answers](threads-locks/hw/questions.md) |
| 29 | Locked data structures | Two counters, a linked list, and a hash table, each with its locking | [answers](threads-locks-usage/hw/questions.md), [code](threads-locks-usage/hw) |
| 30 | Condition variables | Sleep timings that break the wrong producer and consumer code | [answers](threads-cv/hw/questions.md) |
| 31 | Semaphores | Fork and join, rendezvous, barrier, reader-writer locks, and a no-starve mutex | [answers](threads-sema/hw/questions.md), code [1](threads-sema/q1.c), [2](threads-sema/q2.c), [3](threads-sema/q3.c), [4](threads-sema/q4.c), [5](threads-sema/q5.c), [6](threads-sema/q6.c) |
| 32 | Concurrency bugs | Deadlock, and four ways to avoid it | [answers](threads-bugs/hw/questions.md) |
| 33 | Event-based concurrency | TCP servers with `select`, asynchronous I/O, and a file cache | [answers](threads-events/hw/questions.md), [code](threads-events/hw) |

### Persistence

| Ch. | Topic | What I worked on | Answers and code |
|---|---|---|---|
| 37 | Hard disks | Seek and rotation time, and the order in which to serve requests | [answers](file-disks/hw/questions.md) |
| 38 | RAID | Block mapping and speed for RAID 0, 1, 4, and 5 | [answers](file-raid/hw/questions.md) |
| 39 | Files and directories | My own `stat`, `ls`, `tail`, and `find` | [answers](file-intro/hw/questions.md), [code](file-intro/hw) |
| 41 | Fast File System | Where files and directories land on the disk | [answers](file-ffs/hw/questions.md) |
| 42 | Journaling | Damaged file systems, and what a repair tool can do about each | [answers](file-journaling/hw/questions.md) |
| 43 | Log-structured file systems | What each command writes to the log, and which blocks stay live | [answers](file-lfs/hw/questions.md) |
| 44 | SSDs | Direct and log-structured flash, and garbage collection | [answers](file-ssd/hw/questions.md) |
| 45 | Data integrity | XOR, Fletcher, and CRC checksums, and a tool that checks each block | [simulator answers](file-integrity/hw/questions-1.md), [code answers](file-integrity/hw/questions-2.md), [code](file-integrity/hw) |

I have not done the homework for file system implementation, distributed systems, NFS, or AFS.

Timings in the answers come from my own machine. Yours will differ.

## Run one

You need Linux with `git`, `gcc`, `make`, and Python 3.

1. Clone the `playground` branch.

	```sh
	git clone -b playground https://github.com/evilryo0309/ostep-homework.git
	cd ostep-homework
	```

2. Run a simulator. The `-c` flag prints the answers.

	```sh
	python3 cpu-intro/process-run.py -l 4:100,1:0 -c -p
	```

3. Build and run a chapter that has a makefile.

	```sh
	make -C cpu-api/hw
	./cpu-api/hw/q1
	```

4. Build and run a single C file. Add `-pthread` for the thread chapters.

	```sh
	gcc -Wall -o mytail file-intro/hw/q3.c
	./mytail -3 README.md
	```

The scripts that draw charts need the packages in `requirements.txt`. Install them with `pip` in a virtual environment.

## Book sample code

[My copy of the book's sample code](https://github.com/evilryo0309/ostep-code/tree/playground/intro) is in a second repo. I formatted and commented the four programs from the introduction (`cpu`, `mem`, `threads`, and `io`) and their shared header `common.h` while I read that chapter. The built programs are there too. The rest of that repo is the authors' code, unchanged.

## Credit

The book, the questions, and the simulators are by Remzi H. Arpaci-Dusseau and Andrea C. Arpaci-Dusseau. This repo is a fork of [their homework repo](https://github.com/remzi-arpacidusseau/ostep-homework), and all of their files are still here. I changed only the formatting of one of them, `threads-api/main-race.c`. Their guide to the homework is in [README-ostep.md](README-ostep.md).

The answer pages quote the questions from the book so that each answer makes sense by itself. The semaphore programs start from the authors' outlines, and `vm-tlbs/hw/fig19-5.png` is a figure from the book.

The authors' repo has no licence file, so ask them before you reuse their work.
