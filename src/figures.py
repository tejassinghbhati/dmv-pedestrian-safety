"""Print-sized figures with shared labels and a restrained, colour-blind-aware palette."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK = "#16374c"
TEAL = "#147b78"
ORANGE = "#b95625"
BLUE = "#496ca1"
COLORS = [INK, TEAL, ORANGE, BLUE]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.labelcolor": INK, "axes.titlecolor": INK,
                     "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.axisbelow": True, "savefig.facecolor": "white"})


def panels():
    return plt.subplots(2, 2, figsize=(10, 6.7), layout="constrained")


def export(fig, path):
    fig.savefig(path, dpi=320)
    plt.close(fig)


def distributions(frame, value, group, groups, xlabel, out):
    fig, axes = panels()
    hist, ecdf, box, violin = axes.flat
    hist.hist(frame[value], bins=18, color=TEAL, edgecolor="white")
    hist.set(title="A   Distribution", xlabel=xlabel, ylabel="Observations")
    for label, color in zip(groups, COLORS):
        vals = np.sort(frame.loc[frame[group] == label, value].dropna())
        ecdf.step(vals, np.arange(1, len(vals)+1)/len(vals), where="post",
                  label=label, color=color)
    ecdf.set(title="B   Cumulative share", xlabel=xlabel, ylabel="Fraction at or below")
    ecdf.legend(frameon=False, fontsize=8)
    values = [frame.loc[frame[group] == label, value].dropna() for label in groups]
    box.boxplot(values, tick_labels=groups, widths=.48,
                medianprops={"color": ORANGE}, flierprops={"markersize": 2.5})
    box.set(title="C   Median and spread", ylabel=xlabel)
    parts = violin.violinplot(values, showmedians=True, showextrema=False)
    for body, color in zip(parts["bodies"], COLORS):
        body.set_facecolor(color)
        body.set_alpha(.75)
    violin.set_xticks(range(1, len(groups)+1), groups)
    violin.set(title="D   Distribution shape", ylabel=xlabel)
    export(fig, out / "distributions.png")
