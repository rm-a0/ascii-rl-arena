"""Draw the training curves in `runs/`: the mean over seeds and the range of the seeds."""

import csv
import warnings
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files, open no window

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import tyro  # noqa: E402
from matplotlib.ticker import PercentFormatter  # noqa: E402

# Before the first fight ends, every seed is NaN. Leave those points empty.
warnings.filterwarnings("ignore", "Mean of empty slice|All-NaN slice")

# SB3's column names, as ours.
SB3_COLUMNS = {
    "time/total_timesteps": "steps",
    "fights/win_rate": "win_rate",
    "fights/reward": "reward",
    "train/entropy_loss": "entropy",
    "train/clip_fraction": "clip_frac",
}

# Label, color and line style of each method, in the legend order. Only a few hues stay
# apart for every pair and for color-blind readers. So PPO without the clip is a dashed
# line in the PPO hue, the untuned actor-critic is a grey dashed line, and the SB3
# reference is a plum dotted line that lets the PPO line show through where they meet.
METHODS = {
    "ppo": ("PPO", "#257de0", "-"),
    "ppo-noclip": ("PPO, no clip", "#257de0", "--"),
    "sb3": ("SB3 PPO", "#a0307a", ":"),
    "ac-tuned": ("Actor-critic, lr 3e-3", "#f47230", "-"),
    "ac": ("Actor-critic, lr 3e-4", "#8c8c8c", "--"),
}

# Column, title, y label and size in inches of each figure. The small ones go side by
# side in the report, so their text stays readable when printed at half width.
WIDE = (6.4, 3.6)
SMALL = (4.0, 3.0)
# The last field places the legend in a corner that the curves leave empty.
FIGURES = [
    ("win_rate", "Win rate against the moth", "win rate (last 100 fights)", WIDE, "center right"),
    ("reward", "Fight reward", "mean reward (last 100 fights)", WIDE, "center right"),
    ("entropy", "Policy entropy", "entropy (nats)", SMALL, "lower left"),
    ("clip_frac", "Share of clipped samples", "clip fraction", SMALL, "upper right"),
]  # fmt: skip

TEXT = "#191919"
MUTED = "#666666"
GRID = "#e5e5e5"
POINTS = 300  # points on the common step grid
SMOOTH = 300_000  # env steps of the moving average over each run


@dataclass(frozen=True)
class PlotConfig:
    """Settings of the figures."""

    runs: str = "runs"  # folder with one `<name>/seed<k>` folder per run
    out: str = "runs/plots"  # folder for the figures


def read(path: Path) -> dict[str, np.ndarray]:
    """Return each column of a `progress.csv`, with our names. Empty cells are NaN."""
    with path.open() as file:
        rows = list(csv.DictReader(file))
    columns = {
        SB3_COLUMNS.get(name, name): np.array(
            [float(row[name]) if row[name] else np.nan for row in rows]
        )
        for name in rows[0]
    }
    if "train/entropy_loss" in rows[0]:
        columns["entropy"] = -columns["entropy"]  # SB3 logs the negative entropy
    return columns


def curves(
    runs: list[dict[str, np.ndarray]], column: str, grid: np.ndarray
) -> np.ndarray:
    """Return one row per run: `column` on the step grid, NaN where it is unknown.

    Each row is a moving average over `SMOOTH` steps, so that the band shows the spread
    between seeds and not the noise from one update to the next.
    """
    window = np.ones(max(1, round(SMOOTH / (grid[1] - grid[0]))))
    rows = []
    for run in runs:
        known = np.isfinite(run[column])
        steps, values = run["steps"][known], run[column][known]
        row = np.interp(grid, steps, values, left=np.nan, right=np.nan)
        # Average only the known points, also at the ends of the row.
        finite = np.isfinite(row)
        total = np.convolve(np.where(finite, row, 0.0), window, mode="same")
        count = np.convolve(finite.astype(float), window, mode="same")
        rows.append(np.where(finite, total / np.maximum(count, 1), np.nan))
    return np.array(rows)


def seed_text(count: int) -> str:
    """Return "1 seed" or "<count> seeds"."""
    return f"{count} seed" + ("s" if count > 1 else "")


def label_ends(ax: plt.Axes, ends: list[tuple[float, str, str]]) -> None:
    """Write each label at the right of its line end, pushed down if they overlap."""
    low, high = ax.get_ylim()
    gap = (high - low) * 0.08
    placed: list[float] = []
    for y, text, color in sorted(ends, reverse=True):
        y = min(y, high, placed[-1] - gap if placed else high)
        placed.append(y)
        ax.annotate(
            text, (1.01, y), xycoords=("axes fraction", "data"),
            color=TEXT, fontsize=9, va="center",
        )  # fmt: skip
        ax.plot([1.0], [y], marker="o", markersize=4, color=color,
                transform=ax.get_yaxis_transform(), clip_on=False)  # fmt: skip


def draw(
    methods: dict[str, list[dict[str, np.ndarray]]],
    column: str,
    title: str,
    ylabel: str,
    size: tuple[float, float],
    legend: str,
    path: Path,
) -> None:
    """Draw one figure: a mean line and a seed band for each method."""
    shown = {
        name: runs
        for name, runs in methods.items()
        if column in runs[0]
    }
    if not shown:
        return
    end = min(run["steps"][-1] for runs in shown.values() for run in runs)
    grid = np.linspace(0, end, POINTS)

    # The seed count goes in the title if all methods share it, else in each label.
    counts = [len(runs) for runs in shown.values()]
    shared = len(set(counts)) == 1
    if shared:
        title += f", {seed_text(counts[0])} each"

    fig, ax = plt.subplots(figsize=size, dpi=200)
    ends = []
    for name, runs in shown.items():
        label, color, style = METHODS.get(name, (name, MUTED, "-"))
        values = curves(runs, column, grid)
        x = grid / 1e6
        mean = np.nanmean(values, axis=0)
        ax.fill_between(
            x, np.nanmin(values, axis=0), np.nanmax(values, axis=0),
            color=color, alpha=0.15, linewidth=0,
        )  # fmt: skip
        entry = label if shared else f"{label} ({seed_text(len(runs))})"
        ax.plot(x, mean, color=color, linestyle=style, linewidth=1.8 if style == ":" else 1.5, label=entry)
        last = mean[np.isfinite(mean)][-1]
        ends.append((last, label, color))

    ax.set_title(title, loc="left", color=TEXT, fontsize=11)
    ax.set_xlabel("env steps (millions)", color=MUTED, fontsize=9)
    ax.set_ylabel(ylabel, color=MUTED, fontsize=9)
    ax.set_xlim(0, end / 1e6)
    if column == "win_rate":
        ax.set_ylim(0, 1)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(side == "bottom")
    ax.spines["bottom"].set_color(MUTED)
    if column == "clip_frac":
        ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=7, labelcolor=TEXT, loc=legend)
    label_ends(ax, ends)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def steps_to(run: dict[str, np.ndarray], level: float) -> float:
    """Return the env steps until the logged win rate first reaches `level`, or NaN."""
    reached = np.nonzero(run["win_rate"] >= level)[0]
    return run["steps"][reached[0]] if len(reached) else np.nan


def draw_steps_to(
    methods: dict[str, list[dict[str, np.ndarray]]], level: float, path: Path
) -> None:
    """Draw one row per method: a dot per seed at the steps to `level` and a mean tick."""
    names = list(methods)
    end = min(run["steps"][-1] for runs in methods.values() for run in runs) / 1e6
    fig, ax = plt.subplots(figsize=(6.4, 0.45 * len(names) + 0.9), dpi=200)
    for row, name in enumerate(names):
        label, color, _ = METHODS.get(name, (name, MUTED, "-"))
        steps = np.array([steps_to(run, level) for run in methods[name]]) / 1e6
        if np.isnan(steps).all():
            ax.annotate(
                f"not reached in {end:.0f}M steps", (end, row), xytext=(-4, 0),
                textcoords="offset points", ha="right", va="center", color=MUTED,
                fontsize=8,
            )  # fmt: skip
            continue
        ax.scatter(steps, [row] * len(steps), s=28, color=color, zorder=3,
                   edgecolors="white", linewidths=1)  # fmt: skip
        mean = np.nanmean(steps)
        ax.plot([mean, mean], [row - 0.3, row + 0.3], color=TEXT, linewidth=1.5)
        # The y axis runs downwards, so row - 0.3 is above the dots.
        ax.annotate(f"mean {mean:.1f}M", (mean, row - 0.3), xytext=(0, 1),
                    textcoords="offset points", ha="center", va="bottom",
                    color=TEXT, fontsize=7)  # fmt: skip

    ax.set_yticks(range(len(names)), [METHODS.get(n, (n,))[0] for n in names])
    ax.set_ylim(len(names) - 0.4, -0.6)
    ax.set_xlim(0, end)
    ax.set_xlabel("env steps (millions)", color=MUTED, fontsize=9)
    ax.set_title(
        f"Steps until the training win rate first reaches {level:.0%}",
        loc="left", color=TEXT, fontsize=11,
    )  # fmt: skip
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(MUTED)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    cfg = tyro.cli(PlotConfig, description=__doc__)
    methods: dict[str, list[dict[str, np.ndarray]]] = {}
    for path in sorted(Path(cfg.runs).glob("*/seed*/progress.csv")):
        if path.stat().st_size > 0 and len(path.read_text().splitlines()) > 1:
            methods.setdefault(path.parent.parent.name, []).append(read(path))
    # The fixed order first, then any other method.
    methods = {
        name: methods[name]
        for name in [*METHODS, *sorted(methods)]
        if name in methods
    }

    out = Path(cfg.out)
    out.mkdir(parents=True, exist_ok=True)
    for column, title, ylabel, size, legend in FIGURES:
        draw(methods, column, title, ylabel, size, legend, out / f"{column}.png")
    draw_steps_to(methods, 0.5, out / "steps_to_50.png")
    print(f"wrote {len(FIGURES) + 1} figures to {out}/")


if __name__ == "__main__":
    main()
