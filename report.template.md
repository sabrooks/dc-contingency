# Can a {{target}} MW data hall survive a single outage?

**Steady-state N-1 study · dual-path 34.5/13.8 kV supply · synthetic test system**

**Not as built.** One power distribution unit, B1, limits the hall to **{{lim_existing}} MW**. Replacing
it with a 5.5 MVA unit raises the limit to **{{lim_upgraded}} MW** and is the only option tested that
serves {{target}} MW through every single outage.

*All ratings and limits are study assumptions. Tables and results are generated from
[`results/case_results.csv`](results/case_results.csv) by `src/build_report.py`.*

## 1. Decision

{{table:decision}}

- **Until B1 is replaced, cap the hall at {{lim_existing}} MW,** split equally ({{lim_existing}} ÷ 2 per block).
- **Moving load does not avoid the upgrade.** Even if Block 2 can hold more than 5 MW, the existing
  PDUs fall {{short_reassign}} MW short, and both blocks then sit at their limits with no margin. If 5 MW is
  a hard limit per block, the ceiling is {{lim_capped}} MW.
- **After the upgrade,** the most heavily loaded PDU reaches {{worst_upgraded}} % at {{target}} MW, leaving
  {{margin_upgraded}} MW of demand growth.

## 2. The system

![Figure 1](figures/fig1_oneline.png)

Each IT block has one input on path A and one on path B. They share demand equally, and the survivor
takes the whole block when the other is lost. There is no tie between paths.

## 3. The defining case: lose A1 only

With A1 out, both utilities, transformers and UPSs are still available, yet B1 is overloaded.

{{table:defining}}

In normal operation B1 sits at {{b1_c00}} %, which looks comfortable. After the transfer it must supply
{{b1_need}} MVA against a 4.5 MVA rating: **{{b1_c07}} %**, or {{over_c07}} MW too much. The study
does not shed load, so this is an overload, not curtailment.

UPS B is only {{upsb_c07}} % loaded and T2 {{t2_c07}} %. **An upstream capacity check alone would miss
this problem.**

## 4. All ten outages at {{target}} MW

![Figure 2](figures/fig2_heatmaps.png)

{{table:cases}}

Cases {{fails_existing}} fail with the existing B1. They are the four outages that remove Block 1's
A input, whether at the PDU or upstream. None fails after the upgrade.

## 5. How much load can the hall carry?

![Figure 3](figures/fig3_worst_loading.png)

- **The 0.1 MW sweep** passes up to {{swept_existing}} MW with the existing B1 and {{swept_upgraded}} MW with the
  upgrade. Extra runs confirm the exact limits: {{lim_existing}} and {{lim_upgraded}} MW pass, and 0.01 MW more fails.
- **PDUs set every limit.** With the upgrade, no transformer, UPS or voltage limit is exceeded until
  {{upstream_mw}} MW, where {{upstream_what}} overloads first (case {{upstream_case}}).
- **Voltage is not a constraint.** The lowest energized 13.8 kV bus is {{vmin10}} pu at {{target}} MW and
  {{vmin_all}} pu across the whole sweep, against a 0.95 pu limit. Transformer losses at {{target}} MW peak at
  {{loss_max10}} kW.

## 6. Recommendation

**Replace B1 with a 5.5 MVA unit.** It is the smallest change tested that meets the target. With
load split equally, B1 needs at least {{b1_need}} MVA to carry Block 1 alone at {{target}} MW. A 5.5 MVA unit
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
| Cases run | {{n_total}}: {{n_sweep}} in the sweep plus limit checks |
| Nonconvergent cases | {{n_noncon}} |
| Largest gap between scheduled and delivered demand | {{max_unserved}} |
| Largest mismatch, utility import vs demand plus losses | {{max_balance}} |
| Voltage vs closed-form two-bus solution | Agrees within 1e-5 pu (`tests/`) |

**Out of scope.** Transfer continuity and timing, fault clearing, common-mode failures, cooling,
generators, battery autonomy, and facility Tier certification. This study covers capacity after a
successful transfer only.

**Reproduce.** See [README](README.md). Built with DSS-Python {{dss_python}} and Polars {{polars}}.
