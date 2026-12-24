"""Figure 1: one-line of the two supply paths. Ratings come from cases.toml."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle

from hall import CONFIG
from style import CRITICAL, GRAY, INK, SURFACE, save

LW = 1.6


def draw():
    r = CONFIG["ratings"]
    pf = CONFIG["pf"]
    fig, ax = plt.subplots(figsize=(10, 8.6))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set(xlim=(0, 100), ylim=(0, 86))
    ax.axis("off")

    def text(x, y, s, size=9, color=INK, weight="normal", **kw):
        ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, zorder=6, **kw)

    def line(xs, ys, lw=LW, color=INK):
        ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="butt", zorder=2)

    def box(x, y, w, h, ec=INK, lw=LW):
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc=SURFACE, ec=ec, lw=lw, zorder=3))

    def breaker(x, y):
        box(x, y, 1.6, 1.6)

    text(4, 82, "Figure 1. Two independent supply paths, one undersized PDU", 14, weight="bold")
    text(4, 79.3, "Each IT block has two inputs that share its demand equally; if one is lost, "
         "the other takes the whole block. No A/B tie.", 9, GRAY)

    for name, x, ds, side in (("A", 27, (13, 41), "left"), ("B", 73, (59, 87), "right")):
        tx = "T1" if name == "A" else "T2"
        # Labels sit on the outer side of each path so the two halves mirror.
        sx, ha = (x - 5, "right") if side == "left" else (x + 5, "left")
        text(x, 75.2, f"PATH {name}", 10, GRAY, "bold", ha="center")

        ax.add_patch(Circle((x, 70.5), 2.7, fc=SURFACE, ec=INK, lw=LW, zorder=3))
        t = np.linspace(-1, 1, 60)
        ax.plot(x + 1.6 * t, 70.5 + 0.95 * np.sin(np.pi * t), color=INK, lw=1.2, zorder=4)
        text(sx, 70.9, f"Utility {name}", 10.5, weight="bold", ha=ha)
        text(sx, 68.7, "34.5 kV · 1,000 MVA", 8.5, GRAY, ha=ha)

        line([x, x], [67.8, 60.0])
        breaker(x, 64.2)
        for dy in (1.8, -1.8):
            ax.add_patch(Circle((x, 55.7 + dy), 2.6, fc="none", ec=INK, lw=LW, zorder=3))
        text(sx, 56.4, f"{tx} · {r['transformer_mva']:g} MVA", 10.5, weight="bold", ha=ha)
        text(sx, 54.2, "34.5/13.8 kV · Z = 8 %", 8.5, GRAY, ha=ha)

        line([x, x], [51.3, 47])
        line([x - 9, x + 9], [47, 47], lw=5)
        text(x - 10 if side == "left" else x + 10, 47, f"Bus {name} · 13.8 kV", 9.5,
             weight="bold", ha=ha, va="center")

        line([x, x], [47, 33])
        breaker(x, 44)
        box(x, 38.6, 5, 5)
        ax.plot([x - 2.5, x + 2.5], [36.1, 41.1], color=INK, lw=0.9, zorder=4)
        text(sx, 39.3, f"UPS {name} · {r['ups_mw']:g} MW", 10.5, weight="bold", ha=ha)
        text(sx, 37.1, "flag and MW limit", 8.5, GRAY, ha=ha)

        line([ds[0], ds[1]], [33, 33])
        for n, dx in enumerate(ds, start=1):
            pdu = f"{name}{n}"
            weak = pdu == "B1"
            c = CRITICAL if weak else INK
            line([dx, dx], [33, 26.5])
            box(dx, 26.5, 15, 7.4, ec=c, lw=2.6 if weak else LW)
            text(dx, 27.6, f"PDU {pdu}", 10, c, "bold", ha="center", va="center")
            text(dx, 25.2, f"{r['pdu_mva'][pdu]:g} MVA · {r['pdu_mva'][pdu] * pf:.2f} MW", 8.5,
                 c if weak else GRAY, "bold" if weak else "normal", ha="center", va="center")

    # Feeds from each PDU to its block. A2 hops over the B1 feed: they are not connected.
    hop = np.linspace(np.pi / 2, -np.pi / 2, 30)
    feeds = {
        "A1": ([13, 13], [22.8, 9]),
        "B1": ([59, 59, 29, 29], [22.8, 18, 18, 9]),
        "A2": ([41, *(41 + 1.1 * np.cos(hop)), 41, 71, 71],
               [22.8, *(18 + 1.1 * np.sin(hop)), 13.5, 13.5, 9]),
        "B2": ([87, 87], [22.8, 9]),
    }
    for xs, ys in feeds.values():
        line(xs, ys)
        ax.add_patch(Polygon([(xs[-1] - 1.2, 10.4), (xs[-1] + 1.2, 10.4), (xs[-1], 8.8)],
                             closed=True, fc=INK, ec=INK, zorder=4))
    for n, x in ((1, 21), (2, 79)):
        ax.add_patch(Rectangle((x - 15, 4.4), 30, 4.4, fc="#f3f2ee", ec=INK, lw=LW, zorder=3))
        text(x, 6.6, f"IT Block {n} · {CONFIG['target_mw'] / 2:g} MW · {pf} PF lag", 9.5,
             weight="bold", ha="center", va="center")
    text(60.5, 19.6, "undersized", 8.5, CRITICAL, "bold")
    text(4, 1.6, "MW beside each PDU is its nameplate at 0.98 PF. UPSs and PDUs are capacity limits, "
         "not circuit elements. All ratings are study assumptions.", 8, GRAY)
    save(fig, "fig1_oneline.png")


if __name__ == "__main__":
    draw()
