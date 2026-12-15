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

# Extensions

1) Several promise tiers

The idea. One promise for everyone is simple but wasteful: easy shipments get a long promise just to cover the hard ones. Giving every route its own promise is precise, but customers can't follow a dozen different numbers. Tiers sit in between, with two or three promise times, for example "Standard: 8 days" and "Extended: 11 days."

What decides a shipment's tier. It has to be something known at booking, before the shipment moves:

Route structure: the number of inbound legs (1–3) and outbound flights (1–3), which gives up to 9 groups.
Planned time band: for example, a planned total under 200 h, 200–300 h, or over 300 h.

Customers can't choose "express" in this data, so a tier is assigned by route, not bought.

How it works.

Split shipments into groups.
For each group, find the time that covers α% of its shipments (its α-percentile). That's what the group needs.
Sort the groups by that needed time, shortest first.
Split them into 2 or 3 tiers. Each tier promises the longest time any of its groups needs, so every group still hits the target.
Try every split and keep the one with the shortest average promise across all shipments.

Example. Four groups need 150, 180, 240 and 300 hours:

One tier: everyone gets 300 h.
Two tiers: {150, 180} gets 180 h and {240, 300} gets 300 h.
The average promise drops, and nobody misses the target.

What to show. Average promise against the number of tiers, from 1 up to one tier per group. Expect big savings going from 1 to 2 tiers and small ones after that. This chart shows where adding tiers stops being worth it.

Watch-outs. A group with very few shipments, like the 26 with 3 outbound flights, gives a shaky percentile. Merge it with a neighboring group.

2) Updated promises as the shipment moves

The idea. At booking you know very little, so the promise has to be wide. Once some legs have finished, part of the uncertainty is gone, and you can quote a tighter "time remaining." This is like a package-tracking estimate that narrows as the parcel gets closer.

Checkpoints.

Booking: nothing done yet.
All inbound legs done: the slowest one has reached the hub.
Outbound check-in done.
All outbound flights landed: only delivery remains.

How it works.

Time used so far: at each checkpoint, add up the actual durations of the steps already finished on the shipment's critical path.
Time remaining: actual end-to-end time minus time used so far.
Re-quote: the promise for the remaining time is the α-percentile of remaining times across all shipments at that checkpoint.
Compare with the naive update: the original promise T minus time used. If the re-quote is shorter, re-quoting tightens the promise.

A useful twist. Split by how the shipment is doing so far, on time vs. already late at that checkpoint. A shipment running late probably needs a longer remaining promise, and one running early a shorter one. That turns the update into a small early-warning tool.

What to show.

Width of the promise at each checkpoint: the α-percentile of time remaining. This shows how fast uncertainty shrinks.
Re-quote vs. naive update at each checkpoint, in hours saved.
Share of shipments flagged at each checkpoint, where the re-quote says they'll miss the original promise.

What to expect. The dashboard found that 93% of late shipments had their biggest overrun in a delivery step, which is the very last stage. So the promise may stay fairly wide until delivery is the only thing left. That's a finding in itself: it points to delivery as the step to fix.

Watch-outs. Inbound legs run in parallel, so "inbound done" means the slowest one has arrived, not the first. The data has durations, not clock times, so checkpoints are defined by which steps are finished.
