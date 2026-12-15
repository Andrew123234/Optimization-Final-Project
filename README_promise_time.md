# Shortest Reliable Delivery Promise: Cargo 2000 Air Freight

## In one sentence

What is the shortest delivery time we can promise customers while still being on time for a target share of shipments (for example 90%)?

## Why it matters

A freight forwarder has to tell customers when their freight will arrive.

- **Promise too long:** customers go to a faster competitor.
- **Promise too short:** shipments arrive late.

The data has no prices or costs, so we don't put dollar values on either side. We set a **service target** instead and find the shortest promise that meets it.

## Data

| File | What it is |
|---|---|
| `c2k_data_clean.csv` | 3,942 real, anonymized air-freight shipments from the UCI Cargo 2000 dataset. Blank cells mean a leg or flight doesn't exist, not missing data |
| `README.md` | Data dictionary that defines every column |

Source: Metzger, A. (2015). *Cargo 2000 Freight Tracking and Tracing* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5559K (CC BY 4.0)

### How a shipment works

```
 inbound leg i1 ─┐
 inbound leg i2 ─┼──► hub ──► outbound leg o ──► customer
 inbound leg i3 ─┘
```

- A shipment has 1–3 inbound legs that run in parallel, then 1 outbound leg.
- Each leg goes through check-in (`rcs`), 1–3 flights (`dep` and `rcf`), then delivery (`dlv`).
- Every step has a **planned** time (`_p`) and an **actual** time (`_e`), both in minutes.

## The one number we need per shipment

**Actual end-to-end time**, in hours:

```
leg time      = rcs_e + all dep_e and rcf_e that exist + dlv_e
shipment time = (slowest inbound leg time) + (outbound leg time)
```

We take the slowest inbound leg because the outbound leg can't leave the hub until every inbound leg has arrived. This is a critical-path calculation, the same idea as PERT.

Compute **planned end-to-end time** the same way with the `_p` columns. We only use it to compare against today's promises.

## The problem

> **Minimize the promise time T, such that at least α% of shipments arrive within T.**

- **Decision:** T, the promised delivery time in hours.
- **Objective:** make T as small as possible.
- **Constraint:** at least α% of shipments have an actual time ≤ T.
- **Targets to try:** α = 70%, 75%, 80%, 85%, 90%, 95% and 99%.

### How to solve it

1. Compute each shipment's actual end-to-end time.
2. Try T values from 0 to 600 hours in 1-hour steps.
3. For each T, compute the share of shipments with actual time ≤ T.
4. For each target α, the answer is the smallest T whose share is at least α.

Shortcut: the answer is the α-percentile of actual times, for example `np.percentile(times, 90)`. Use the grid search anyway to show the method and to draw the curve.

### What this problem is *not*

It isn't max flow or min-cost flow. The data has no capacities, costs or route choices, since each shipment's path is fixed. It's a **chance-constrained, or quantile, problem** with a critical-path calculation in front of it.

## Extensions we're doing

1. **A promise for each route type.** Solve the problem separately for shipments with 1, 2 and 3 inbound legs. Simpler routes should get shorter promises. Compare the average promise with using one T for everyone.
2. **Step-level buffers.** Instead of one total T, choose a multiplier on each step type's planned time (check-in, departure, arrival, delivery). Minimize total planned time while keeping at least α% on time. In today's plans, delivery and check-in look padded and departures look under-planned. This extension tests that.
3. **The price of reliability.** From the T-vs-α curve, report how many extra hours each added point of on-time rate costs, for example "going from 90% to 95% adds X hours."

## Deliverables

- [ ] Clean script or notebook that computes end-to-end times. Check it against the dataset totals: 3,942 shipments and 11,874 legs.
- [ ] **Chart 1:** promise time T against on-time target α.
- [ ] **Chart 2:** best T by number of inbound legs, at α = 90%.
- [ ] **Table:** α, best T, and today's planned time at the same on-time rate. Today's plans run about 73% on time.
- [ ] Step-level buffer results: the multiplier for each step and the hours saved.
- [ ] Short write-up of findings and limitations.

## Things to watch out for

- **Long tail.** 46 shipments are more than 30 days late, and a few are more than 100 days late, probably recording errors. They barely move T at 70–90%, but they matter a lot at 95–99%. Report results with and without them.
- **Units.** The raw data is in minutes. Convert to hours for results.
- **Overfitting.** For the step-level extension, fit on a random 70% of shipments and check the on-time rate on the other 30%.
- **No costs, dates or names.** Airports are masked, and there are no prices, dates or carriers. Don't claim dollar savings.

## One-line pitch

"Using 3,942 real air-freight shipments, we found the shortest delivery promise that meets a reliability target, and showed how much extra time each extra point of reliability costs."
