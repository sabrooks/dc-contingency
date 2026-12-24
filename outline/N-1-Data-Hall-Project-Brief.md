# Can a 10 MW data hall survive a single outage?

**Project brief | Steady-state N-1 analysis of a dual-path electrical system**

A 10 MW data hall has two supply paths and four power distribution units (PDUs). One unit, B1, is intentionally undersized. At normal load it operates at just **56.7%** of its rating. Loss of its partner A1 puts **113.4%** on B1 even though both upstream UPS systems remain available.

**Decision.** Can the operator serve all 10 MW after any single modeled outage? Determine the interim load limit, test whether reassigning IT load can avoid an upgrade, and evaluate replacing B1 with a 5.5 MVA unit.

The numerical benchmarks below come from load allocation and nameplate arithmetic. The power-flow study will check voltage, losses and upstream limits.

## 1. Define the test system

Use a synthetic data hall intended for 2N service. Each IT block has two independent inputs. The two inputs share demand equally when available. If either input loses power, the surviving input takes the entire block. No tie connects A and B.

| Component | Path A | Path B |
|---|---|---|
| Utility equivalent | 34.5 kV, 1,000 MVA fault level | Same, independent source |
| Transformer | T1, 12.5 MVA, 34.5/13.8 kV | T2, same rating |
| UPS capacity | UPS A, 12 MW | UPS B, 12 MW |
| IT Block 1, 5 MW | A1, 5.5 MVA | **B1, 4.5 MVA** |
| IT Block 2, 5 MW | A2, 5.5 MVA | B2, 5.5 MVA |

Use 1.0 pu sources with X/R of 10. Set transformer impedance to 8%, with 0.5% resistance and 7.984% reactance. Use fixed taps and balanced, constant-power loads at 0.98 lagging power factor.

Represent each PDU as an aggregate capacity limit on a load referred to the 13.8 kV bus. Represent each UPS as a path availability flag and an MW limit. Ignore downstream losses and voltage drops. Include transformer losses in utility import. Exclude cooling, standby generation, battery autonomy and transfer timing.

## 2. Run the defining case first

Open A1 while keeping both utility sources, transformers and UPS systems available. Only Block 1 should transfer. This isolates the local bottleneck from any loss of upstream capacity.

| Load point | Normal MW | A1 out, MW | A1 out, % of rating |
|---|---:|---:|---:|
| A1 | 2.5 | 0 | Out |
| A2 | 2.5 | 2.5 | 46.4% |
| B1 | 2.5 | 5.0 | **113.4%** |
| B2 | 2.5 | 2.5 | 46.4% |
| Total IT served | 10.0 | 10.0 | |

UPS B carries 7.5 MW, or 62.5% of its 12 MW rating. This case shows why an upstream capacity check alone can miss the overload.

At 0.98 PF, B1 must supply 5 / 0.98 = **5.102 MVA**. Its existing rating permits 4.5 × 0.98 = **4.41 MW**. Record a **0.59 MW overload in real-power terms**. Only count that amount as curtailed if the model actually sheds load.

## 3. Expand to ten single outages

Start every case from the intact system. Treat each path outage as sustained, with no alternate energy source on that path. Assume transfers succeed and evaluate the resulting steady state.

| Case | Unavailable component | Expected PDU result at 10 MW before upgrade |
|---|---|---|
| C00 | None | All within ratings |
| C01, C03, C05 | Utility A, T1, UPS A respectively | B1 overloads. B2 carries 5 MW within rating |
| C02, C04, C06 | Utility B, T2, UPS B respectively | A1 and A2 each carry 5 MW within rating |
| C07 | A1 | B1 overloads |
| C08 | A2 | B2 takes Block 2 within rating |
| C09 | B1 | A1 takes Block 1 within rating |
| C10 | B2 | A2 takes Block 2 within rating |

**Acceptance criteria.** Serve all scheduled IT demand. Keep every online PDU and transformer at or below its MVA rating, each UPS at or below its MW rating, and energized 13.8 kV buses between 0.95 and 1.05 pu. These are project assumptions. Flag nonconvergent cases for review and exclude them from demonstrated passing capacity.

## 4. Compare operating options

Sweep 5–15 MW in 0.1 MW increments with equal block loading. At each step, run C00–C10 before and after replacing B1. That gives 2,222 case evaluations. Record the highest demand that passes every outage and the first failing case above it.

| Option | PDU-only N-1 ceiling | Implication |
|---|---:|---|
| Keep B1, split demand equally | 2 × 4.5 × 0.98 = **8.82 MW** | Limit each block to 4.41 MW |
| Keep B1, reassign IT demand | (4.5 + 5.5) × 0.98 = **9.80 MW** | Block 1 carries 4.41 MW and Block 2 carries 5.39 MW |
| Replace B1 with 5.5 MVA, split equally | 2 × 5.5 × 0.98 = **10.78 MW** | At 10 MW, the most heavily loaded surviving PDU reaches 92.8% |

The reallocation case assumes Block 2 can physically accommodate more than 5 MW of IT equipment. Test it separately at 9.80 MW. Even with that flexibility, the existing PDUs fall 0.20 MW short of the target. If 5 MW is a hard block limit, cap Block 2 there and report a 9.41 MW ceiling.

Expect the equal-split sweep to return 8.8 and 10.7 MW if PDUs govern. Verify the exact limits with additional runs at 8.82 and 10.78 MW. If another constraint binds earlier, report that lower limit and explain why.

## 5. Implement and verify

Use DSS-Python on macOS for the two source-transformer paths and four load objects. Python can allocate demand with a two-input availability check per block. Use Polars for the case table and Matplotlib for the figures.

1. Reset the network and remove one component. Mark all downstream inputs on that path unavailable.
2. Divide each block’s MW among its available inputs. With no available inputs, record the whole block as unserved. Set unavailable loads to zero.
3. Solve the energized network. Check actual delivered MW against scheduled demand, especially if voltages leave the constant-power range.
4. Record case ID, B1 rating, block demands, served and unserved MW, both bus voltages, equipment loading, convergence and every violated limit.
5. Check that served plus unserved MW equals scheduled demand. Reconcile utility import with served demand plus modeled losses.

**Regression checks.** At 10 MW, the original PDU ratings should produce exactly four PDU overload cases, C01, C03, C05 and C07. After upgrading B1, no PDU should overload at 10 MW. Outages with identical surviving loads should give equivalent results on the surviving path.

## 6. Publish the report

Deliver a short GitHub-readable `report.md`, the DSS model, Python scripts and a CSV of case results.

- **Figure 1.** One-line diagram showing the separate A/B paths and B1’s rating.
- **Figure 2.** Before-and-after loading heatmaps at 10 MW. Mark offline equipment separately from zero loading.
- **Figure 3.** Worst N-1 loading versus IT demand, showing the 100% rating line and 10 MW target.
- **Decision table.** Compare the interim cap, load reassignment and replacement. State the limiting case, equipment and remaining margin.

Close with the smallest change that meets the target under the modeled assumptions. This study addresses capacity after transfer. Transfer continuity, fault clearing, common-mode failures and facility Tier certification remain outside scope.
