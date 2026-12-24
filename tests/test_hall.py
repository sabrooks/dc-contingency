"""Allocation and power-flow checks, plus the brief's benchmarks and regression checks."""

from math import sqrt

import pytest

from hall import CONFIG, allocate, col, offline_components, run_case

CASES = CONFIG["cases"]
OLD, NEW = 4.5, 5.5


def run(case, mw=10.0, b1=OLD):
    return run_case((mw / 2, mw / 2), {CASES[case]} - {""}, b1)


def failures(blocks, b1):
    return [c for c, out in CASES.items() if not run_case(blocks, {out} - {""}, b1)["passes"]]


def test_upstream_outage_takes_down_its_path():
    assert offline_components({"T1"}) == {"T1", "UPS A", "A1", "A2"}
    assert offline_components({"B1"}) == {"B1"}
    with pytest.raises(ValueError):
        offline_components({"T3"})


def test_block_with_no_input_is_unserved():
    pdu, unserved = allocate((5, 5), {"A1", "B1"})
    assert unserved == 5 and pdu == {"A1": 0, "A2": 2.5, "B1": 0, "B2": 2.5}
    r = run_case((5, 5), {"A1", "B1"}, OLD)
    assert r["unserved_mw"] == pytest.approx(5, abs=1e-6) and "unserved load" in r["violations"]


def test_total_blackout():
    r = run_case((5, 5), {"Utility A", "Utility B"}, OLD)
    assert r["served_mw"] == 0 and r["unserved_mw"] == 10 and not r["passes"]


def test_defining_case():
    normal, r = run("C00"), run("C07")
    assert normal["passes"] and normal["b1_pct"] == pytest.approx(56.7, abs=0.05)
    assert r["b1_pct"] == pytest.approx(113.4, abs=0.05)
    assert r["a2_pct"] == pytest.approx(46.4, abs=0.05) == r["b2_pct"]
    assert r["ups_b_pct"] == pytest.approx(62.5, abs=0.01)
    assert r["pdu_overload_mw"] == pytest.approx(0.59, abs=1e-3)
    assert r["served_mw"] == pytest.approx(10, abs=1e-6)


def test_regression_overload_cases():
    assert failures((5, 5), OLD) == ["C01", "C03", "C05", "C07"]
    assert failures((5, 5), NEW) == []


@pytest.mark.parametrize("v", CONFIG["verify"], ids=lambda v: v["name"])
def test_limits(v):
    b1 = OLD if v["b1"] == "existing" else NEW
    assert failures(tuple(v["at"]), b1) == []
    assert failures(tuple(v["above"]), b1)


@pytest.mark.parametrize("group, bus", [(("C01", "C03", "C05"), "b"), (("C02", "C04", "C06"), "a")])
def test_equivalent_outages_match_on_surviving_path(group, bus):
    keys = ["served_mw", f"v_bus_{bus}_pu", *(col(e) for e in (
        ("T2", "UPS B", "B1", "B2") if bus == "b" else ("T1", "UPS A", "A1", "A2")))]
    ref, *rest = (run(c) for c in group)
    for r in rest:
        for k in keys:
            assert r[k] == pytest.approx(ref[k], abs=1e-5)


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("mw", [5.0, 10.0, 15.0])
def test_balances(case, mw):
    r = run(case, mw)
    assert r["converged"]
    assert r["served_mw"] + r["unserved_mw"] == pytest.approx(mw)
    assert r["served_mw"] == pytest.approx(mw, abs=1e-5)
    assert r["import_mw"] == pytest.approx(r["served_mw"] + r["loss_mw"], abs=1e-4)


@pytest.mark.parametrize("mw", [5.0, 10.0, 15.0])
def test_voltage_matches_two_bus_solution(mw):
    """|V|^2 from the quadratic for a constant P,Q load behind R + jX, on a 12.5 MVA base."""
    zs = 12.5 / 1000
    r = 0.005 + zs / sqrt(101)
    x = sqrt(0.08**2 - 0.005**2) + 10 * zs / sqrt(101)
    p = mw / 12.5
    q = p * sqrt(1 / 0.98**2 - 1)
    b = 1 - 2 * (r * p + x * q)
    v = sqrt((b + sqrt(b * b - 4 * (r * r + x * x) * (p * p + q * q))) / 2)
    assert run("C01", mw)["v_bus_b_pu"] == pytest.approx(v, abs=1e-5)
