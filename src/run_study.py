"""Run every case and write results/case_results.csv.
    uv run python src/run_study.py
"""

import polars as pl

from hall import CONFIG, REPO, run_case

RESULTS = REPO / "results" / "case_results.csv"
B1 = {"existing": CONFIG["ratings"]["pdu_mva"]["B1"],
      "upgraded": CONFIG["ratings"]["b1_upgrade_mva"]}


def run_set(study: str, b1: str, blocks: tuple[float, float]) -> list[dict]:
    """All outage cases at one load point."""
    return [{"study": study, "b1": b1, "case": cid}
            | run_case(blocks, {out} if out else set(), B1[b1])
            for cid, out in CONFIG["cases"].items()]


def sweep_levels() -> list[float]:
    s = CONFIG["sweep"]
    n = round((s["stop_mw"] - s["start_mw"]) / s["step_mw"])
    return [round(s["start_mw"] + i * s["step_mw"], 6) for i in range(n + 1)]


def main():
    rows = []
    for b1 in B1:
        for mw in sweep_levels():
            rows += run_set("sweep", b1, (mw / 2, mw / 2))
    for v in CONFIG["verify"]:
        for side in ("at", "above"):
            rows += run_set(f"{v['name']} ({side})", v["b1"], tuple(v[side]))
    df = pl.DataFrame(rows, infer_schema_length=None)
    RESULTS.parent.mkdir(exist_ok=True)
    df.with_columns(pl.selectors.float().round(6)).write_csv(RESULTS)
    print(f"{df.height} cases ({df.filter(pl.col('study') == 'sweep').height} sweep), "
          f"{(~df['converged']).sum()} nonconvergent -> {RESULTS.relative_to(REPO)}")


if __name__ == "__main__":
    main()
