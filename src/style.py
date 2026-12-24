"""Shared figure colors and output helper."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from hall import REPO

INK = "#0b0b0b"
GRAY = "#52514e"
LIGHT = "#9a9994"
GRID = "#e4e3df"
SURFACE = "#ffffff"
BLUE = "#257de0"
ORANGE = "#f47230"
CRITICAL = "#c62f30"
BLUES = ["#eef5fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced"]
FIGURES = REPO / "figures"


def save(fig, name):
    FIGURES.mkdir(exist_ok=True)
    out = FIGURES / name
    fig.savefig(out, dpi=170, facecolor=SURFACE)
    plt.close(fig)
    print(out.relative_to(REPO))
