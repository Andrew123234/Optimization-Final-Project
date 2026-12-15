# Air Freight Delivery Promise Optimization

## Research objective and data

Find the shortest delivery promises that satisfy a specified historical on-time requirement using the supplied Cargo 2000 data. Model 1 chooses one universal promise; Model 2 assigns promises by route complexity (one, two, or three inbound legs). These models optimize customer commitments, not physical transportation or airport routing.

`project_official_data.csv` contains 3,942 shipments and 98 columns. Model 1 validates the raw data and computes actual shipment hours as

$$X_i=\frac{\max_{l\in I_i}A_{il}+A_{io}}{60},$$

where leg durations sum their required activities in minutes. Planned hours $P_i$ use the same calculation. This assumes simultaneous inbound starts and an outbound stage after consolidation. Structural blanks represent nonexistent legs or flights; required missing durations are not imputed. Model 2 reuses Model 1's processed data. Historical shipment-specific plans achieve **73.41%** on-time delivery; this baseline differs from a common promise.

Dataset attribution: Metzger (2015), *Cargo 2000 Freight Tracking and Tracing*, UCI, DOI: `10.24432/C5559K`.

## Formulations and solution methods

For either fitting sample, let $N$ be its shipment count, $X_i$ actual hours, $\alpha$ the reliability target, and $k=\lceil\alpha N\rceil$. Binary $y_i$ certifies a shipment counted toward coverage. Targets are 70%, 75%, 80%, 85%, 90%, 95%, and 99%.

**Model 1 — universal promise** (`optimization.ipynb`): continuous $T\geq0$ promises the same hours to every shipment.

$$\min T\quad\text{subject to}\quad T\geq X_i y_i\ \forall i,\quad\sum_i y_i\geq k,\quad y_i\in\{0,1\}.$$

**Model 2 — route-complexity promises** (`route_specific_optimization.ipynb`): continuous $T_j\geq0$ promises hours to category $j\in\{1,2,3\}$. Let $j(i)$ be shipment $i$'s category and $N_j$ its category count.

$$\min\frac{1}{N}\sum_{j=1}^3N_jT_j\quad\text{subject to}\quad T_{j(i)}\geq X_i y_i\ \forall i,\quad\sum_i y_i\geq k,\quad y_i\in\{0,1\}.$$

Category promises are weighted by shipment counts. Reliability is constrained **overall**, allowing different coverage by category. There are no category reliability floors or constraints requiring $T_1\leq T_2\leq T_3$.

Both are mixed-integer linear programs solved with Gurobi. Observed duration maxima provide valid promise bounds. Model 2 uses feasible fitting-sample warm starts, shortest-first certificate ordering within categories, and a configurable 120-second limit per solve. Solver status, runtime, gap, and Model 2 objective bounds are recorded. Only certified optima are called optimal. Achieved reliability is computed directly from actual durations versus assigned promises with a tolerance of $10^{-5}$ hours; a zero certificate does not necessarily indicate lateness.

### Independent verification

- **Model 1:** sort fitting durations and verify $T^*=X_{(k)}$. This exact order statistic, rather than an interpolated percentile, satisfies the finite-sample count requirement. Gurobi is not computationally necessary for this baseline.
- **Model 2:** define $C_j(q)=(N_j/N)X_{j,(q)}$, with $C_j(0)=0$. Dynamic programming combines categories using $d_{new}[s+q]=\min\{d_{new}[s+q],d[s]+C_j(q)\}$. Nondecreasing costs allow verification at exactly $k$ certificates. Compare objective values, since equally optimal category promises may differ.
- Model 2 also compares against independent category order statistics, each enforcing its own target, and checks that its optimal in-sample average promise is no worse than either feasible benchmark.

All seven full-data and seven training fits in each model have saved `OPTIMAL` status. The analytical checks and all 14 Model 2 dynamic programming comparisons agree within tolerance.

## Shared training/testing evaluation

Model 1 creates a 70/30 split stratified by inbound leg count with `random_state=42`: **2,759 training** and **1,183 testing** shipments. It exports `train_test_assignments.csv`. Model 2 joins those exact assignments by unique shipment ID and verifies completeness, nonoverlap, sample sizes, and Model 1 coverage. It does not resample.

Both fit training promises without testing outcomes and evaluate on the same held-out shipments. Model 2 averages testing promises using testing category proportions. Full-data fits describe historical trade-offs; held-out results are the primary generalization comparison. Compare matching samples, not full-data promises against training-only fits.

## Verified findings

Full-data optimal average promises, in hours:

| Target | Model 1 | Model 2 | Promise reduction |
|---|---:|---:|---:|
| 70% | 283.65 | 278.85 | 1.69% |
| 75% | 313.77 | 309.24 | 1.44% |
| 80% | 357.32 | 351.44 | 1.64% |
| 85% | 422.62 | 408.11 | 3.43% |
| 90% | 536.05 | 514.02 | 4.11% |
| 95% | 713.77 | 691.86 | 3.07% |
| 99% | 1,154.32 | 1,127.18 | 2.35% |

At the 90% target, Model 2's category promises are **426.15, 544.75, and 570.50 hours**, with coverage of **89.07%, 91.65%, and 89.39%**, respectively. Its average promise is **22.03 hours shorter** than Model 1's. The largest relative full-data reduction occurs at this target.

On held-out shipments at that target, training-fitted Model 1 promises **537.10 hours** and achieves **90.19%** reliability. Model 2 averages **515.96 hours** and achieves **89.35%** reliability: **21.14 fewer promised hours**, accompanied by lower reliability. Model 2 misses every testing target in this split; Model 1 meets the 90%, 95%, and 99% testing targets. Shorter promises alone do not establish better service performance.

Sources: `universal_model_results.csv`, `universal_model_validation.csv`, `model_1_vs_model_2_comparison.csv`, `route_specific_model_results.csv`, and `route_specific_model_validation.csv`; findings were cross-checked against saved notebook outputs and verification CSVs.

## Dependencies and execution

Use Python 3 with Jupyter, IPython, pandas, NumPy, matplotlib, scikit-learn, and gurobipy:

```bash
python3 -m pip install jupyter ipython pandas numpy matplotlib scikit-learn gurobipy
python3 -m jupyter notebook
```

From this project directory, select the environment containing those packages and run all cells in `optimization.ipynb`, then `route_specific_optimization.ipynb`. Model 2 requires Model 1's processed data, split assignments, and results. A valid Gurobi license is required; license errors are reported explicitly. Network access may be required for license authentication. `nbformat` and `nbclient` support optional programmatic notebook execution.

The notebooks already contain executed outputs. Rerunning writes their generated exports; work in a copied project directory if the current artifacts must be preserved.

## Exported files

CSV durations are in hours unless a column explicitly states days; reliability rates and relative reductions are proportions. Figures are 300-DPI PNGs.

**`universal_model_outputs/`**

| File | Contents |
|---|---|
| `processed_shipments.csv` | IDs, categories, planned/actual leg and total durations, delays, historical on-time indicators. |
| `train_test_assignments.csv` | Shared shipment IDs, inbound leg counts, and split labels. |
| `universal_model_results.csv` | Full-data fits, promises, achieved coverage, and solver diagnostics. |
| `universal_model_validation.csv` | Training-fitted promises and train/test reliability. |
| `analytical_validation.csv` | Exact order-statistic comparisons. |
| `baseline_summary.csv` | Overall and category-level historical statistics. |
| `01_*.png`–`04_*.png` | Duration distribution, ECDF, reliability/promise trade-off, and train/test coverage. |

**`route_specific_model_outputs/`**

| File | Contents |
|---|---|
| `route_specific_model_results.csv` | Full-data category promises, weighted objective, coverage, and solver diagnostics. |
| `route_specific_model_validation.csv` | Matched train/test evaluation and category test reliability. |
| `model_1_vs_model_2_comparison.csv` | Promise reductions and coverage, labeled full/train/test. |
| `route_category_summary.csv` | Descriptive statistics by complexity. |
| `route_specific_shipment_predictions.csv` | Held-out shipment promises and on-time indicators for both models at each target. |
| `independent_quantile_comparison.csv` | Joint versus independent-category and universal benchmarks. |
| `discrete_verification.csv` | Full-data and training objective comparisons with exact dynamic programming. |
| `training_solver_results.csv` | Training-fit promises and complete solver diagnostics. |
| `test_category_performance.csv` | Category-level test coverage for both models and the historical baseline. |
| `model_2_methodology.tex` | Report methodology draft; requires LaTeX `amsmath`. |
| `01_*.png`–`05_*.png` | Category durations/promises, model comparison, category coverage, and held-out reliability. |

## Limitations

Historical coverage does not guarantee future reliability, and random splitting does not test chronological drift. Duration calculations depend on the parallel-start assumption. All valid extremes remain, including **46 shipments delayed more than 30 days**. Model 2 can allocate uneven reliability across categories; promises need not increase with complexity. The current objectives minimize promised hours subject to coverage and do not penalize the severity of lateness. No financial or demand data support claims of dollar savings or customer retention. Model 3 and the proposed lateness-penalty extension are outside these implementations.
