"""Figures 2 and 3, drawn from results/case_results.csv."""

import matplotlib.pyplot as plt
import polars as pl
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch, Rectangle

from hall import CONFIG, EQUIPMENT, PDUS, col
from style import BLUE, BLUES, CRITICAL, GRAY, GRID, INK, LIGHT, ORANGE, SURFACE, save

LIMIT = 100 + CONFIG["limits"]["loading_tol_pct"]
CMAP = LinearSegmentedColormap.from_list("load", BLUES)
B1_MVA = {"existing": CONFIG["ratings"]["pdu_mva"]["B1"],
          "upgraded": CONFIG["ratings"]["b1_upgrade_mva"]}


def heatmaps(df: pl.DataFrame):
    target = CONFIG["target_mw"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.6), sharey=True)
    fig.subplots_adjust(left=0.115, right=0.985, top=0.79, bottom=0.09, wspace=0.05)
    for ax, (b1, mva) in zip(axes, B1_MVA.items()):
        d = df.filter(pl.col("study") == "sweep", pl.col("b1") == b1,
                      pl.col("demand_mw") == target).sort("case")
        for i, row in enumerate(d.iter_rows(named=True)):
            for j, e in enumerate(EQUIPMENT):
                p = row[col(e)]
                kw = {"ha": "center", "va": "center", "fontsize": 9}
                if p is None:
                    ax.add_patch(Rectangle((j, i), 1, 1, fc="#f3f2ee", ec=LIGHT, hatch="////",
                                           lw=0))
                elif p > LIMIT:
                    ax.add_patch(Rectangle((j, i), 1, 1, fc=CRITICAL, lw=0))
                    ax.text(j + .5, i + .5, f"▲ {p:.1f}", color="white", weight="bold", **kw)
                else:
                    ax.add_patch(Rectangle((j, i), 1, 1, fc=CMAP(p / 100), lw=0))
                    ax.text(j + .5, i + .5, f"{p:.1f}", color=INK, **kw)
        n = d.height
        for k in range(1, n):
            ax.axhline(k, color=SURFACE, lw=2)
        for k in range(1, len(EQUIPMENT)):
            ax.axvline(k, color=SURFACE, lw=2)
        ax.axvline(4, color=SURFACE, lw=7)
        ax.set(xlim=(0, len(EQUIPMENT)), ylim=(n, 0))
        ax.set_xticks([k + .5 for k in range(len(EQUIPMENT))], EQUIPMENT)
        ax.set_yticks([k + .5 for k in range(n)],
                      [f"{c}  {'Intact' if u == 'None' else u + ' out'}"
                       for c, u in zip(d["case"], d["unavailable"])])
        ax.tick_params(length=0, labelsize=9.5, colors=INK)
        ax.xaxis.tick_top()
        ax.spines[:].set_visible(False)
        fails = d.filter(~pl.col("passes")).height
        ax.set_title(f"B1 at {mva:g} MVA: " + (f"{fails} cases overload" if fails
                     else "every case passes"), loc="left", fontsize=11, weight="bold", pad=10)
    fig.text(0.015, 0.95, f"Figure 2. Replacing B1 clears every overload at {target:g} MW",
             fontsize=14, weight="bold", color=INK)
    fig.text(0.015, 0.912, "Loading as % of rating, by outage case (rows) and equipment (columns)",
             fontsize=9.5, color=GRAY)
    fig.legend(handles=[
        Patch(fc=CMAP(0.0), ec=LIGHT, label="0 % (energized, no load)"),
        Patch(fc=CMAP(1.0), label="100 %"),
        Patch(fc=CRITICAL, label="▲ over rating"),
        Patch(fc="#f3f2ee", ec=LIGHT, hatch="////", label="offline"),
    ], loc="lower left", bbox_to_anchor=(0.105, 0.012), ncols=4, frameon=False, fontsize=9)
    save(fig, "fig2_heatmaps.png")


def worst_loading(df: pl.DataFrame, limits: dict[str, float]):
    """limits: exact equal-split ceiling in MW per B1 option."""
    s = df.filter(pl.col("study") == "sweep", pl.col("case") != "C00")
    pdu = s.group_by("b1", "demand_mw").agg(
        pl.max_horizontal(pl.max(col(e)) for e in PDUS).alias("pct")).sort("demand_mw")
    up = s.filter(pl.col("b1") == "upgraded").group_by("demand_mw").agg(
        pl.max_horizontal(pl.max(col(e)) for e in EQUIPMENT if e not in PDUS).alias("pct")
    ).sort("demand_mw")

    fig, ax = plt.subplots(figsize=(10, 6))
    fig.subplots_adjust(left=0.075, right=0.80, top=0.84, bottom=0.10)
    ax.axhline(100, color=INK, lw=1.2, zorder=2)
    ax.text(5.05, 101.5, "100 % of rating", fontsize=9, color=INK)
    target = CONFIG["target_mw"]
    ax.axvline(target, color=GRAY, lw=1.2, ls=(0, (4, 3)), zorder=2)
    ax.text(target - 0.08, 41, f"{target:g} MW target", fontsize=9, color=GRAY, ha="right")

    lines = [("existing", ORANGE, "Worst PDU,\nB1 at 4.5 MVA"),
             ("upgraded", BLUE, "Worst PDU,\nB1 at 5.5 MVA")]
    for b1, color, label in lines:
        d = pdu.filter(pl.col("b1") == b1)
        ax.plot(d["demand_mw"], d["pct"], color=color, lw=2, zorder=4)
        ax.text(15.12, d["pct"][-1], label, fontsize=9.5, color=INK, va="center")
        x = limits[b1]
        ax.plot([x], [100], "o", ms=9, color=color, mec=SURFACE, mew=2, zorder=5)
        ax.text(x - 0.12, 103.5 if b1 == "existing" else 108, f"{x:.2f} MW", fontsize=10,
                weight="bold", color=INK, ha="right" if b1 == "existing" else "center", zorder=6)
    ax.plot(up["demand_mw"], up["pct"], color=LIGHT, lw=2, zorder=3)
    ax.text(15.12, up["pct"][-1] - 1.5, "Worst transformer\nor UPS", fontsize=9.5, color=INK,
            va="center")
    ax.set(xlim=(5, 15), ylim=(38, 175))
    ax.set_xlabel("IT demand, MW (split equally between blocks)", color=GRAY)
    ax.set_ylabel("Worst N-1 loading, % of rating", color=GRAY)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(LIGHT)
    ax.tick_params(colors=GRAY)
    fig.text(0.015, 0.945, "Figure 3. B1 sets the limit below 10 MW; replacing it moves the limit "
             "above", fontsize=13.5, weight="bold", color=INK)
    fig.text(0.015, 0.905, "Highest loading across outages C01–C10. Dots mark the verified N-1 "
             "limits.", fontsize=9.5, color=GRAY)
    save(fig, "fig3_worst_loading.png")
