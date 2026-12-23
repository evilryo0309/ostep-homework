"""Draw every graph again from the raw data in data/, and write the tables in results.md.

Each function in GRAPHS returns the figure of one graph.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import tables
from tables import RUNS, summary

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
    "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "figure.facecolor": "white", "savefig.dpi": 130,
})


def two_runs(title, xlabel, ylabel, draw, legend=True):
    """One panel for each run, on the same scale."""
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, layout="constrained")
    figure.suptitle(title, x=0.01, ha="left", fontsize=12, fontweight="bold")
    for axis, run in zip(axes, RUNS):
        axis.set_title(run.replace("run-", "Run "), loc="left", color=MUTED, fontsize=10)
        axis.set_xlabel(xlabel)
        draw(axis, run)
        if axis.get_yscale() == "linear":
            axis.set_ylim(bottom=0)
        axis.tick_params(length=0)
    axes[0].set_ylabel(ylabel)
    if legend:
        axes[0].legend(loc="upper left")
    return figure


def line(axis, points, label, color):
    """The median as a line, the middle half of the repeats as a band."""
    xs = sorted(points)
    axis.plot(xs, [points[x].median for x in xs], color=color, linewidth=2, marker="o", markersize=6,
              markeredgecolor="white", markeredgewidth=1, label=label)
    axis.fill_between(xs, [points[x].low for x in xs], [points[x].high for x in xs], color=color, alpha=0.15, linewidth=0)


def powers_of_two(axis, ticks):
    axis.set_xscale("log", base=2)
    axis.set_xticks(ticks, [f"{tick:,}" for tick in ticks])
    axis.minorticks_off()


def reference(axis, y, label):
    axis.axhline(y, color=MUTED, linewidth=1.5, linestyle=(0, (4, 3)), label=label)


def series(run, experiment, by, x, value, **only):
    """{series: {x: Summary}} for one run."""
    result = {}
    for (name, position), cell in summary(run, experiment, [by, x], value, **only).items():
        result.setdefault(name, {})[int(position)] = cell
    return result


def tlb():
    def draw(axis, run):
        lines = series(run, "tlb", "layout", "pages", "ns_per_access")
        line(axis, lines["same"], "Same offset in every page (the original program)", ORANGE)
        line(axis, lines["spread"], "A different cache line in every page", BLUE)
        powers_of_two(axis, [1, 4, 12, 32, 128, 512, 2048, 8192])
    return two_runs("The jump after 12 pages goes away when the pages stop sharing a cache set",
                    "Pages touched", "ns per access", draw)


def tlb_limits():
    def draw(axis, run):
        lines = series(run, "tlb_chase", "layout", "lines", "ns_per_access")
        line(axis, lines["spread"], "One line in each page", ORANGE)
        line(axis, lines["dense"], "The same lines packed 64 to a page", BLUE)
        powers_of_two(axis, [16, 32, 96, 256, 1024, 2048, 8192])
        axis.set_yscale("log", base=2)
        axis.set_yticks([1, 2, 4, 8, 16, 32, 64, 128], ["1", "2", "4", "8", "16", "32", "64", "128"])
    return two_runs("The real TLB limits: one line per page starts to cost more past 96 pages, and much more near 2,048",
                    "Cache lines visited", "ns per load, log scale", draw)


def counter_threads():
    def draw(axis, run):
        lines = series(run, "approximate_counter", "layout", "threads", "ms", threshold="1024")
        line(axis, lines["packed"], "Original layout, counters 8 bytes apart", ORANGE)
        line(axis, lines["padded"], "Padded, counters 128 bytes apart", BLUE)
        reference(axis, lines["packed"][1].median, "One thread, original layout")
        powers_of_two(axis, [1, 2, 4, 8, 16])
    return two_runs("Threshold 1024: most of the slowdown goes away when each local counter has its own cache line",
                    "Threads, 1,000,000 increments each", "ms", draw)


def counter_threshold():
    def draw(axis, run):
        lines = series(run, "approximate_counter", "layout", "threshold", "ms", threads="8")
        line(axis, lines["packed"], "Original layout, counters 8 bytes apart", ORANGE)
        line(axis, lines["padded"], "Padded, counters 128 bytes apart", BLUE)
        powers_of_two(axis, [1, 4, 16, 64, 256, 1024])
    return two_runs("8 threads: the original counter stops improving long before the padded one", "Threshold", "ms", draw)


def mutex_counter():
    def draw(axis, run):
        cells = summary(run, "mutex_counter", ["threads"], "ms")
        per_increment = {int(t): type(c)(*(v / int(t) for v in c[:3]), c.count) for (t,), c in cells.items()}
        line(axis, per_increment, "One lock, one counter", BLUE)
        powers_of_two(axis, [1, 2, 4, 8, 16, 32, 100])
    return two_runs("One increment of the mutex counter costs no more with 100 threads than with 8, on 8 CPUs",
                    "Threads", "ns per increment", draw, legend=False)


def linked_list():
    def draw(axis, run):
        lines = series(run, "list", "lock", "threads", "ms")
        line(axis, lines["hand over hand"], "Hand over hand", ORANGE)
        line(axis, lines["one lock"], "One lock", BLUE)
        powers_of_two(axis, [1, 2, 4, 8, 16])
    return two_runs("Linked list: 10,000 lookups in each thread", "Threads", "ms", draw)


def hash_table():
    def draw(axis, run):
        lines = series(run, "hash_table", "lock", "threads", "ms")
        line(axis, lines["one lock"], "One lock", ORANGE)
        line(axis, lines["lock per bucket"], "One lock per bucket", BLUE)
        powers_of_two(axis, [1, 2, 4, 8, 16])
    return two_runs("Hash table: 100,000 inserts in each thread", "Threads", "ms", draw)


def checksum():
    def draw(axis, run):
        cells = summary(run, "checksum", ["checksum"], "ms", megabytes="100")
        names = ["read only", "XOR", "Fletcher", "CRC-16"]
        values = [cells[(name,)] for name in names]
        axis.bar(names, [v.median for v in values], width=0.4, color=[MUTED, BLUE, BLUE, BLUE],
                 yerr=[[v.median - v.low for v in values], [v.high - v.median for v in values]], ecolor=INK)
        for x, value in enumerate(values):
            axis.annotate(f"{value.median:.0f}", (x, value.high), xytext=(0, 4), textcoords="offset points", ha="center")
        axis.set_axisbelow(True)
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True, layout="constrained")
    figure.suptitle("Time to read and check a 100 MiB file", x=0.01, ha="left", fontsize=12, fontweight="bold")
    for axis, run in zip(axes, RUNS):
        axis.set_title(run.replace("run-", "Run "), loc="left", color=MUTED, fontsize=10)
        draw(axis, run)
        axis.tick_params(length=0)
    axes[0].set_ylabel("ms")
    return figure


def ls_trace():
    figure, axis = plt.subplots(figsize=(8, 4.6), layout="constrained")
    figure.suptitle("How many pages does ls need? LRU hit rate", x=0.01, ha="left", fontsize=12, fontweight="bold")
    sizes = tables.LS_SIZES
    for name, label, color in (("full", "The whole trace, 865,103 references", BLUE), ("short", "The first 5,000 references", ORANGE)):
        rates = tables.ls_hit_rates(name)
        axis.plot(sizes, [rates[size] for size in sizes], color=color, linewidth=2, marker="o", markersize=6,
                  markeredgecolor="white", label=label)
    powers_of_two(axis, sizes)
    reference(axis, 95, "95%")
    axis.set(xlabel="Cache size in pages", ylabel="Hit rate, %")
    axis.set_ylim(40, 101)
    axis.tick_params(length=0)
    axis.legend(loc="lower right")
    return figure


def locality():
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True, layout="constrained")
    figure.suptitle("80/20 workload: LRU against random eviction, 10 seeds", x=0.01, ha="left", fontsize=12, fontweight="bold")
    for axis, references in zip(axes, ("200", "5000")):
        lines = series(RUNS[0], "locality", "policy", "cache", "hit_rate", references=references)
        line(axis, lines["LRU"], "LRU", BLUE)
        line(axis, lines["RAND"], "Random", ORANGE)
        axis.set_title(f"{int(references):,} references", loc="left", color=MUTED, fontsize=10)
        axis.set_xticks([10, 20, 40])
        axis.set_xlabel("Cache size in pages")
        axis.set_ylim(0, 100)
        axis.tick_params(length=0)
    axes[0].set_ylabel("Hit rate, %")
    axes[0].legend(loc="upper left")
    return figure


GRAPHS = {
    "tlb": tlb,
    "tlb-limits": tlb_limits,
    "counter-threads": counter_threads,
    "counter-threshold": counter_threshold,
    "mutex-counter": mutex_counter,
    "list": linked_list,
    "hash-table": hash_table,
    "checksum": checksum,
    "ls-trace": ls_trace,
    "locality": locality,
}


def main(folder):
    """Write graphs/*.png and results.md in `folder`."""
    out = folder / "graphs"
    out.mkdir(exist_ok=True)
    for name, draw in GRAPHS.items():
        figure = draw()
        figure.savefig(out / f"{name}.png", metadata={"Software": None})
        plt.close(figure)
    (folder / "results.md").write_text(tables.results(), encoding="utf-8")
    print(f"drew {len(GRAPHS)} graphs in {out} and wrote results.md")


if __name__ == "__main__":
    main(tables.HERE)
