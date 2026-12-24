"""Demand allocation, power flow and limit checks for one outage case."""

import tomllib
from math import hypot
from pathlib import Path

from dss import DSS

REPO = Path(__file__).resolve().parents[1]
MODEL = REPO / "model" / "data_hall.dss"
CONFIG = tomllib.loads((REPO / "cases.toml").read_text())

PATHS = {
    "A": {"utility": "Utility A", "tx": "T1", "ups": "UPS A", "pdus": ("A1", "A2"),
          "source": "Vsource.source", "bus": "busa"},
    "B": {"utility": "Utility B", "tx": "T2", "ups": "UPS B", "pdus": ("B1", "B2"),
          "source": "Vsource.utilb", "bus": "busb"},
}
EQUIPMENT = ("T1", "T2", "UPS A", "UPS B", "A1", "A2", "B1", "B2")
PDUS = ("A1", "A2", "B1", "B2")
COMPONENTS = ("Utility A", "Utility B", *EQUIPMENT)


def offline_components(out: set[str]) -> set[str]:
    """The outaged components plus everything on the same path that loses power as a result."""
    unknown = out - set(COMPONENTS)
    if unknown:
        raise ValueError(f"unknown components: {sorted(unknown)}")
    off = set(out)
    for p in PATHS.values():
        chain = (p["utility"], p["tx"], p["ups"])
        for i, c in enumerate(chain):
            if c in out:
                off.update(chain[i:], p["pdus"])
                break
    return off


def allocate(blocks_mw: tuple[float, float], off: set[str]) -> tuple[dict[str, float], float]:
    """Split each block equally among its live inputs. Returns MW per PDU and scheduled MW
    that no input can serve."""
    pdu_mw = dict.fromkeys(PDUS, 0.0)
    unserved = 0.0
    for n, mw in enumerate(blocks_mw, start=1):
        live = [p for p in (f"A{n}", f"B{n}") if p not in off]
        for p in live:
            pdu_mw[p] = mw / len(live)
        if not live:
            unserved += mw
    return pdu_mw, unserved


def _power(element: str) -> tuple[float, float]:
    """MW and Mvar into terminal 1 of the element."""
    c = DSS.ActiveCircuit
    c.SetActiveElement(element)
    e = c.ActiveCktElement
    s = e.Powers[: 2 * e.NumConductors]
    return sum(s[0::2]) / 1e3, sum(s[1::2]) / 1e3


def solve_network(pdu_mw: dict[str, float], off: set[str]) -> dict:
    """Reload the intact model, remove the offline equipment, solve and read results."""
    DSS.AllowChangeDir = False
    cmd = DSS.Text
    cmd.Command = f'Redirect "{MODEL}"'
    for p in PATHS.values():
        if p["utility"] in off:
            cmd.Command = f"Edit {p['source']} enabled=no"
        if p["tx"] in off:
            cmd.Command = f"Edit Transformer.{p['tx']} enabled=no"
    for pdu, mw in pdu_mw.items():
        if pdu in off:
            cmd.Command = f"Edit Load.{pdu} kW=0 enabled=no"
        else:
            cmd.Command = f"Edit Load.{pdu} kW={mw * 1e3!r} PF={CONFIG['pf']}"

    c = DSS.ActiveCircuit
    c.Solution.Solve()
    r = {"converged": c.Solution.Converged, "pdu": {}, "tx_mva": {}, "v_pu": {},
         "import_mw": 0.0, "loss_mw": 0.0}
    for pdu in PDUS:
        r["pdu"][pdu] = (0.0, 0.0) if pdu in off else _power(f"Load.{pdu}")
    for name, p in PATHS.items():
        if p["utility"] not in off:
            r["import_mw"] -= _power(p["source"])[0]  # source reports power into itself
        if p["tx"] in off:
            r["tx_mva"][p["tx"]] = r["v_pu"][name] = None
            continue
        r["tx_mva"][p["tx"]] = hypot(*_power(f"Transformer.{p['tx']}"))
        r["loss_mw"] += c.ActiveCktElement.Losses[0] / 1e6  # W
        c.SetActiveBus(p["bus"])
        v = c.ActiveBus.puVmagAngle[0::2]
        r["v_pu"][name] = sum(v) / len(v)
    return r


def run_case(blocks_mw: tuple[float, float], out: set[str], b1_mva: float) -> dict:
    """Evaluate one case and return a flat record. Loading is None for offline equipment."""
    ratings, limits = CONFIG["ratings"], CONFIG["limits"]
    pdu_rating = ratings["pdu_mva"] | {"B1": b1_mva}
    off = offline_components(out)
    pdu_mw, no_input_mw = allocate(blocks_mw, off)
    net = solve_network(pdu_mw, off)

    demand = sum(blocks_mw)
    served = sum(p for p, _ in net["pdu"].values())
    pct = {}
    for p in PATHS.values():
        pct[p["tx"]] = None if p["tx"] in off else (
            100 * net["tx_mva"][p["tx"]] / ratings["transformer_mva"])
        pct[p["ups"]] = None if p["ups"] in off else (
            100 * sum(net["pdu"][d][0] for d in p["pdus"]) / ratings["ups_mw"])
        for d in p["pdus"]:
            pct[d] = None if d in off else 100 * hypot(*net["pdu"][d]) / pdu_rating[d]

    over = [e for e in EQUIPMENT
            if pct[e] is not None and pct[e] > 100 + limits["loading_tol_pct"]]
    violations = [f"{e} overload" for e in over]
    violations += [f"bus {n} voltage" for n, v in net["v_pu"].items()
                   if v is not None and not limits["vmin_pu"] <= v <= limits["vmax_pu"]]
    if abs(demand - served) > limits["served_tol_mw"]:
        violations.append("unserved load")
    if not net["converged"]:
        violations.append("nonconvergent")

    row = {
        "unavailable": "; ".join(sorted(out)) or "None",
        "b1_mva": b1_mva,
        "block1_mw": blocks_mw[0],
        "block2_mw": blocks_mw[1],
        "demand_mw": demand,
        "served_mw": served,
        "unserved_mw": demand - served,
        "no_input_mw": no_input_mw,
        "import_mw": net["import_mw"],
        "loss_mw": net["loss_mw"],
        "v_bus_a_pu": net["v_pu"]["A"],
        "v_bus_b_pu": net["v_pu"]["B"],
    }
    row |= {f"{d.lower()}_mw": net["pdu"][d][0] for d in PDUS}
    row |= {col(e): pct[e] for e in EQUIPMENT}
    row |= {
        # Real-power excess over PDU nameplate. Reported, not shed: the load is still served.
        "pdu_overload_mw": sum(max(0.0, net["pdu"][d][0] - pdu_rating[d] * CONFIG["pf"])
                               for d in over if d in PDUS),
        "converged": net["converged"],
        "passes": not violations,
        "violations": "; ".join(violations),
    }
    return row


def col(equipment: str) -> str:
    """CSV column for an equipment loading, e.g. 'UPS A' -> 'ups_a_pct'."""
    return equipment.lower().replace(" ", "_") + "_pct"
