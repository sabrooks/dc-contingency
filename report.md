# Can a 10 MW data hall survive a single outage?

**Steady-state N-1 study · dual-path 34.5/13.8 kV supply · synthetic test system**

**Not as built.** One power distribution unit, B1, limits the hall to **8.82 MW**. Replacing
it with a 5.5 MVA unit raises the limit to **10.78 MW** and is the only option tested that
serves 10 MW through every single outage.

*All ratings and limits are study assumptions. Tables and results are generated from
[`results/case_results.csv`](results/case_results.csv) by `src/build_report.py`.*

## 1. Decision

| Option | N-1 limit | Margin to target | Meets 10 MW? | Limiting equipment | First failure above the limit |
|---|---|---|---|---|---|
| Interim cap: keep B1, equal split | **8.82 MW** | -1.18 MW | No | B1 | 8.83 MW: C01, C03, C05, C07 |
| Keep B1, reassign load, Block 2 held to 5 MW | **9.41 MW** | -0.59 MW | No | B1 | 9.42 MW: C01, C03, C05, C07 |
| Keep B1, reassign load freely | **9.80 MW** | -0.20 MW | No | A2, B1, B2 | 9.81 MW: C01, C02, C03, C04, C05, C06, C08, C10 |
| **Replace B1 with 5.5 MVA**, equal split | **10.78 MW** | +0.78 MW | **Yes** | A1, A2, B1, B2 | 10.79 MW: C01, C02, C03, C04, C05, C06, C07, C08, C09, C10 |

- **Until B1 is replaced, cap the hall at 8.82 MW,** split equally (8.82 ÷ 2 per block).
- **Moving load does not avoid the upgrade.** Even if Block 2 can hold more than 5 MW, the existing
  PDUs fall 0.20 MW short, and both blocks then sit at their limits with no margin. If 5 MW is
  a hard limit per block, the ceiling is 9.41 MW.
- **After the upgrade,** the most heavily loaded PDU reaches 92.8 % at 10 MW, leaving
  0.78 MW of demand growth.

## 2. The system

![Figure 1](figures/fig1_oneline.png)

Each IT block has one input on path A and one on path B. They share demand equally, and the survivor
takes the whole block when the other is lost. There is no tie between paths.

## 3. The defining case: lose A1 only

With A1 out, both utilities, transformers and UPSs are still available, yet B1 is overloaded.

| Load point | Normal, MW | A1 out, MW | A1 out, % of rating |
|---|---|---|---|
| A1 | 2.5 | 0.0 | offline |
| A2 | 2.5 | 2.5 | 46.4 |
| B1 | 2.5 | 5.0 | **113.4** |
| B2 | 2.5 | 2.5 | 46.4 |

In normal operation B1 sits at 56.7 %, which looks comfortable. After the transfer it must supply
5.102 MVA against a 4.5 MVA rating: **113.4 %**, or 0.59 MW too much. The study
does not shed load, so this is an overload, not curtailment.

UPS B is only 62.5 % loaded and T2 62.1 %. **An upstream capacity check alone would miss
this problem.**

## 4. All ten outages at 10 MW

![Figure 2](figures/fig2_heatmaps.png)

| Case | Unavailable | Worst loading, B1 at 4.5 MVA | Result | Worst loading, B1 at 5.5 MVA | Result |
|---|---|---|---|---|---|
| C00 | None | B1 56.7 % | pass | A1, A2, B1, B2 46.4 % | pass |
| C01 | Utility A | B1 113.4 % | **B1 overload** | B1, B2 92.8 % | pass |
| C02 | Utility B | A1, A2 92.8 % | pass | A1, A2 92.8 % | pass |
| C03 | T1 | B1 113.4 % | **B1 overload** | B1, B2 92.8 % | pass |
| C04 | T2 | A1, A2 92.8 % | pass | A1, A2 92.8 % | pass |
| C05 | UPS A | B1 113.4 % | **B1 overload** | B1, B2 92.8 % | pass |
| C06 | UPS B | A1, A2 92.8 % | pass | A1, A2 92.8 % | pass |
| C07 | A1 | B1 113.4 % | **B1 overload** | B1 92.8 % | pass |
| C08 | A2 | B2 92.8 % | pass | B2 92.8 % | pass |
| C09 | B1 | A1 92.8 % | pass | A1 92.8 % | pass |
| C10 | B2 | A2 92.8 % | pass | A2 92.8 % | pass |

Cases C01, C03, C05, C07 fail with the existing B1. They are the four outages that remove Block 1's
A input, whether at the PDU or upstream. None fails after the upgrade.

## 5. How much load can the hall carry?

![Figure 3](figures/fig3_worst_loading.png)

- **The 0.1 MW sweep** passes up to 8.8 MW with the existing B1 and 10.7 MW with the
  upgrade. Extra runs confirm the exact limits: 8.82 and 10.78 MW pass, and 0.01 MW more fails.
- **PDUs set every limit.** With the upgrade, no transformer, UPS or voltage limit is exceeded until
  12.0 MW, where T2 overloads first (case C01).
- **Voltage is not a constraint.** The lowest energized 13.8 kV bus is 0.977 pu at 10 MW and
  0.962 pu across the whole sweep, against a 0.95 pu limit. Transformer losses at 10 MW peak at
  44 kW.

## 6. Recommendation

**Replace B1 with a 5.5 MVA unit.** It is the smallest change tested that meets the target. With
load split equally, B1 needs at least 5.102 MVA to carry Block 1 alone at 10 MW. A 5.5 MVA unit
clears that and matches the other three PDUs, so no single PDU is the weak point.

## 7. Method and checks

| Item | Assumption |
|---|---|
| Utilities | Two independent 34.5 kV sources, 1.0 pu, 1,000 MVA, X/R = 10 |
| Transformers | 12.5 MVA, Z = 8 %, R = 0.5 %, fixed taps; loading judged at the 34.5 kV side |
| UPS and PDU | Availability flags and capacity limits; no losses or voltage drop |
| Loads | Balanced, constant P and Q at 0.98 lagging |
| Pass criteria | All demand served; every rating respected; energized 13.8 kV buses at 0.95–1.05 pu |

Every case starts from the intact model, removes one component and everything it feeds, reallocates
demand and solves the power flow.

| Check | Result |
|---|---|
| Cases run | 2,310: 2,222 in the sweep plus limit checks |
| Nonconvergent cases | 0 |
| Largest gap between scheduled and delivered demand | ≤ 1 W |
| Largest mismatch, utility import vs demand plus losses | ≤ 1 W |
| Voltage vs closed-form two-bus solution | Agrees within 1e-5 pu (`tests/`) |

**Out of scope.** Transfer continuity and timing, fault clearing, common-mode failures, cooling,
generators, battery autonomy, and facility Tier certification. This study covers capacity after a
successful transfer only.

**Reproduce.** See [README](README.md). Built with DSS-Python 0.15.7 and Polars 2.2.0.
