"""Draw the figures and fill report.template.md from saved results, writing report.md.
    uv run python src/build_report.py

Every {{placeholder}} in the template must be filled; the build fails if any is left.
"""

import re
from importlib.metadata import version

import polars as pl

from fig_oneline import draw as draw_oneline
from fig_results import heatmaps, worst_loading
from hall import CONFIG, EQUIPMENT, PDUS, REPO, col
from run_study import B1, RESULTS

TEMPLATE = REPO / "report.template.md"
REPORT = REPO / "report.md"
TARGET = CONFIG["target_mw"]
LOADING = [col(e) for e in EQUIPMENT]


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def ceiling(df: pl.DataFrame) -> float:
    """Highest swept demand at which it and every lower step pass all cases."""
    best = None
    for mw, ok in (df.group_by("demand_mw").agg(pl.col("passes").all())
                   .sort("demand_mw").iter_rows()):
        if not ok:
            break
        best = mw
    if best is None:
        raise ValueError("no swept level passes")
    return best


def worst(df: pl.DataFrame) -> tuple[float, list[str]]:
    """Highest loading among the outage cases, and the equipment at that loading."""
    m = {e: df.filter(pl.col("case") != "C00")[col(e)].max() for e in EQUIPMENT}
    top = max(m.values())
    return top, [e for e in EQUIPMENT if m[e] > top - 0.01]


def watts(mw: pl.Series) -> str:
    """Largest magnitude in W. The CSV is rounded to 1 W, so nothing finer is claimed."""
    return f"≤ {max(1, round(mw.abs().max() * 1e6))} W"


def failing(df: pl.DataFrame) -> list[str]:
    return df.filter(~pl.col("passes"))["case"].to_list()


def verified(df: pl.DataFrame, name: str) -> dict:
    """Confirm a limit passes and the step above it fails, then describe it."""
    at = df.filter(pl.col("study") == f"{name} (at)")
    above = df.filter(pl.col("study") == f"{name} (above)")
    if failing(at) or not failing(above):
        raise SystemExit(f"verification of '{name}' failed: at={failing(at)}")
    pct, equipment = worst(at)
    return {"mw": at["demand_mw"][0], "pct": pct, "equipment": equipment,
            "first_fail_mw": above["demand_mw"][0], "fails": failing(above)}


def load_results() -> pl.DataFrame:
    return pl.read_csv(RESULTS, infer_schema_length=None).with_columns(
        pl.col("violations").fill_null(""))


def main():
    df = load_results()
    sweep = df.filter(pl.col("study") == "sweep")
    lim = {k: verified(df, n) for k, n in {
        "existing": "equal split, existing B1", "upgraded": "equal split, upgraded B1",
        "reassign": "reassigned load", "capped": "reassigned load, Block 2 capped at 5 MW"}.items()}
    at10 = {b: sweep.filter(pl.col("b1") == b, pl.col("demand_mw") == TARGET) for b in B1}
    up_top, _ = worst(at10["upgraded"])
    c07 = at10["existing"].row(by_predicate=pl.col("case") == "C07", named=True)
    upstream = [c for e, c in zip(EQUIPMENT, LOADING) if e not in PDUS]
    # First swept level at which something other than a PDU goes over its limit.
    not_pdu = sweep.filter(pl.col("b1") == "upgraded").filter(
        pl.any_horizontal(pl.col(c) > 100 + CONFIG["limits"]["loading_tol_pct"] for c in upstream)
        | pl.col("violations").str.contains("bus|unserved|nonconvergent")
    ).sort("demand_mw", "case").row(0, named=True)
    volts = pl.concat([d[c] for d in at10.values() for c in ("v_bus_a_pu", "v_bus_b_pu")])
    all_v = pl.concat([df["v_bus_a_pu"], df["v_bus_b_pu"]])

    def pct(x):
        return "offline" if x is None else f"**{x:.1f}**" if x > 100.001 else f"{x:.1f}"

    def option(label, k, meets):
        x = lim[k]
        return [label, f"**{x['mw']:.2f} MW**", f"{x['mw'] - TARGET:+.2f} MW", meets,
                ", ".join(x["equipment"]), f"{x['first_fail_mw']:.2f} MW: {', '.join(x['fails'])}"]

    b1_need = TARGET / 2 / CONFIG["pf"]
    v = {
        "target": f"{TARGET:g}",
        "lim_existing": f"{lim['existing']['mw']:.2f}",
        "lim_upgraded": f"{lim['upgraded']['mw']:.2f}",
        "lim_reassign": f"{lim['reassign']['mw']:.2f}",
        "lim_capped": f"{lim['capped']['mw']:.2f}",
        "short_reassign": f"{TARGET - lim['reassign']['mw']:.2f}",
        "swept_existing": f"{ceiling(sweep.filter(pl.col('b1') == 'existing')):.1f}",
        "swept_upgraded": f"{ceiling(sweep.filter(pl.col('b1') == 'upgraded')):.1f}",
        "margin_upgraded": f"{lim['upgraded']['mw'] - TARGET:.2f}",
        "worst_upgraded": f"{up_top:.1f}",
        "b1_c00": f"{at10['existing']['b1_pct'][0]:.1f}",
        "b1_c07": f"{c07['b1_pct']:.1f}",
        "over_c07": f"{c07['pdu_overload_mw']:.2f}",
        "b1_need": f"{b1_need:.3f}",
        "fails_existing": ", ".join(failing(at10["existing"])),
        "upsb_c07": f"{c07['ups_b_pct']:.1f}",
        "t2_c07": f"{c07['t2_pct']:.1f}",
        "upstream_mw": f"{not_pdu['demand_mw']:.1f}",
        "upstream_what": " and ".join(e for e in EQUIPMENT if e not in PDUS
                                      and (not_pdu[col(e)] or 0) > 100.001),
        "upstream_case": not_pdu["case"],
        "vmin10": f"{volts.min():.3f}",
        "vmin_all": f"{all_v.min():.3f}",
        "loss_max10": f"{1000 * at10['existing']['loss_mw'].max():.0f}",
        "n_sweep": f"{sweep.height:,}",
        "n_total": f"{df.height:,}",
        "n_noncon": (~df["converged"]).sum(),
        "max_unserved": watts(df["unserved_mw"]),
        "max_balance": watts(df["import_mw"] - df["served_mw"] - df["loss_mw"]),
        "dss_python": version("dss-python"),
        "polars": version("polars"),
        "table:decision": table(
            ["Option", "N-1 limit", "Margin to target", "Meets 10 MW?", "Limiting equipment",
             "First failure above the limit"],
            [option("Interim cap: keep B1, equal split", "existing", "No"),
             option("Keep B1, reassign load, Block 2 held to 5 MW", "capped", "No"),
             option("Keep B1, reassign load freely", "reassign", "No"),
             option("**Replace B1 with 5.5 MVA**, equal split", "upgraded", "**Yes**")]),
        "table:defining": table(
            ["Load point", "Normal, MW", "A1 out, MW", "A1 out, % of rating"],
            [[p, f"{at10['existing'][p.lower() + '_mw'][0]:.1f}", f"{c07[p.lower() + '_mw']:.1f}",
              pct(c07[col(p)])] for p in PDUS]),
        "table:cases": table(
            ["Case", "Unavailable", "Worst loading, B1 at 4.5 MVA", "Result",
             "Worst loading, B1 at 5.5 MVA", "Result"],
            [[a["case"], a["unavailable"], *case_cells(a), *case_cells(b)]
             for a, b in zip(at10["existing"].iter_rows(named=True),
                             at10["upgraded"].iter_rows(named=True))]),
    }

    draw_oneline()
    heatmaps(df)
    worst_loading(df, {b: lim[b]["mw"] for b in B1})

    out = re.sub(r"\{\{([\w:]+)\}\}", lambda m: str(v.get(m[1], m[0])), TEMPLATE.read_text())
    left = sorted(set(re.findall(r"\{\{([\w:]+)\}\}", out)))
    if left:
        raise SystemExit(f"unfilled placeholders: {left}")
    REPORT.write_text(out)
    print(REPORT.relative_to(REPO))


def case_cells(row: dict) -> list[str]:
    live = {e: row[col(e)] for e in EQUIPMENT if row[col(e)] is not None}
    top = max(live.values())
    names = ", ".join(e for e in live if live[e] > top - 0.01)
    return [f"{names} {top:.1f} %", "pass" if row["passes"] else f"**{row['violations']}**"]


if __name__ == "__main__":
    main()
