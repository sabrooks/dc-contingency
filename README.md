# N-1 contingency study of a 10 MW data hall

<img src="figures/One-page%20contingency.png" alt="One-page summary: replacing one undersized PDU, B1, lets a data hall carry its full 10 MW after any single outage" width="816">

Can a dual-path data hall serve all 10 MW after any single outage? Not with its undersized PDU, B1:
the limit is 8.82 MW. Replacing B1 with a 5.5 MVA unit raises it to 10.78 MW.

**[Read the report](report.md)**

![Loading heatmaps before and after replacing B1](figures/fig2_heatmaps.png)

## Reproduce

Requires [uv](https://docs.astral.sh/uv/). OpenDSS runs natively on macOS through
[DSS-Python](https://github.com/dss-extensions/DSS-Python).

```sh
uv sync
uv run python src/run_study.py      # 2,310 cases, ~10 s -> results/case_results.csv
uv run python src/build_report.py   # figures and report.md
uv run pytest
```

## Layout

| Path | Purpose |
|---|---|
| `outline/` | Project brief |
| `cases.toml` | Ratings, limits, outage list, sweep and verification runs |
| `model/data_hall.dss` | Sources, transformers and four loads |
| `src/hall.py` | Demand allocation, power flow and limit checks for one case |
| `src/run_study.py` | Runs every case and writes the CSV |
| `src/fig_oneline.py`, `src/fig_results.py` | Figures |
| `src/build_report.py` | Fills `report.template.md` to write `report.md` |
| `report.template.md` | Report narrative; edit this, not `report.md` |
| `results/case_results.csv` | One row per case; blank loading means the equipment is offline |

All ratings are study assumptions for a synthetic system. Code is [MIT](LICENSE).
