# Cargo 2000 Freight Tracking and Tracing: data dictionary

Source: UCI Machine Learning Repository, dataset 382
https://archive.ics.uci.edu/dataset/382/cargo+2000+freight+tracking+and+tracing

## What the data is

These are sanitized, anonymized tracking and tracing events from a freight forwarder that follows the Cargo 2000 (C2K) air-cargo standard. They cover five months of operations.

- **3,942 shipments**, also called process instances. There is one row per shipment.
- **11,874 transport legs.** 7,932 of them are inbound and 3,942 are outbound.
- **56,082 service events**, also called activities.
- **98 columns.** Every value is an integer.

### How a shipment is structured

```
 inbound leg i1 ─┐
 inbound leg i2 ─┼──► hub (consolidation) ──► outbound leg o ──► customer
 inbound leg i3 ─┘
```

- A shipment has **1 to 3 inbound legs** (`i1`, `i2`, `i3`). They run in parallel and meet at a hub.
- It then has **exactly 1 outbound leg** (`o`).
- Every leg follows the same sequence of steps:

```
RCS  ──►  DEP_1 ──► RCF_1  ──►  DEP_2 ──► RCF_2  ──►  DEP_3 ──► RCF_3  ──►  DLV
check-in  flight 1            flight 2 (optional)    flight 3 (optional)    delivery
```

A leg's `_hops` value says how many flights (DEP/RCF pairs) it actually has. The rest of the flight columns are empty.

## Column naming

Every leg column is built as **`<leg>_<step>[_<flight>]_<suffix>`**.

| Part | Values | Meaning |
|---|---|---|
| `<leg>` | `i1`, `i2`, `i3` | First, second and third inbound transport legs |
| | `o` | The outbound transport leg |
| `<step>` | `rcs` | **Freight check-in**: freight received and checked in at the departure airport |
| | `dep` | **Departure** of a flight segment: freight departed on the flight |
| | `rcf` | **Arrival** of a flight segment: freight received at the arrival airport |
| | `dlv` | **Freight delivery**: freight delivered at the leg's destination |
| `<flight>` | `1`, `2`, `3` | Which flight (segment) of the leg. Used only for `dep` and `rcf` |
| `<suffix>` | `p` | **Planned** duration of the step, in minutes |
| | `e` | **Effective (actual)** duration of the step, in minutes |
| | `place` | **Airport ID** where the step happens, masked for confidentiality. Used only for `dep` and `rcf` |

Each leg also has two ID columns: `<leg>_legid` and `<leg>_hops`.

## Full variable list

### Shipment-level columns

| Column | Type | Range | Definition |
|---|---|---|---|
| `nr` | int | 0–3942 | Unique ID of the shipment (process instance). See the note below |
| `legs` | int | 1–3 | Number of inbound transport legs in the shipment |

### Columns for each leg

These 24 columns exist for each of `i1`, `i2`, `i3` and `o`, which makes 96 columns. Replace `<L>` with the leg prefix.

| Column | Unit | Definition |
|---|---|---|
| `<L>_legid` | ID | Unique ID of this transport leg (1–14664) |
| `<L>_rcs_p` | minutes | Planned duration of freight check-in |
| `<L>_rcs_e` | minutes | Actual duration of freight check-in |
| `<L>_dep_1_p` | minutes | Planned duration of flight 1 departure |
| `<L>_dep_1_e` | minutes | Actual duration of flight 1 departure |
| `<L>_dep_1_place` | airport ID | Airport where flight 1 departs |
| `<L>_rcf_1_p` | minutes | Planned duration of flight 1 arrival |
| `<L>_rcf_1_e` | minutes | Actual duration of flight 1 arrival |
| `<L>_rcf_1_place` | airport ID | Airport where flight 1 arrives |
| `<L>_dep_2_p` | minutes | Planned duration of flight 2 departure |
| `<L>_dep_2_e` | minutes | Actual duration of flight 2 departure |
| `<L>_dep_2_place` | airport ID | Airport where flight 2 departs |
| `<L>_rcf_2_p` | minutes | Planned duration of flight 2 arrival |
| `<L>_rcf_2_e` | minutes | Actual duration of flight 2 arrival |
| `<L>_rcf_2_place` | airport ID | Airport where flight 2 arrives |
| `<L>_dep_3_p` | minutes | Planned duration of flight 3 departure |
| `<L>_dep_3_e` | minutes | Actual duration of flight 3 departure |
| `<L>_dep_3_place` | airport ID | Airport where flight 3 departs |
| `<L>_rcf_3_p` | minutes | Planned duration of flight 3 arrival |
| `<L>_rcf_3_e` | minutes | Actual duration of flight 3 arrival |
| `<L>_rcf_3_place` | airport ID | Airport where flight 3 arrives |
| `<L>_dlv_p` | minutes | Planned duration of freight delivery |
| `<L>_dlv_e` | minutes | Actual duration of freight delivery |
| `<L>_hops` | count | Number of flights in this leg (1–3 in this file) |

Airport IDs are masked numbers between 100 and 815, not real IATA codes. The same ID always means the same airport.

## Empty cells

In `c2k_data_clean.csv`, an empty cell means **the step or leg doesn't exist** for that shipment. The original file marks these with `?`.

- `i2_*` and `i3_*` are empty when the shipment has fewer inbound legs. Check `legs`.
- `dep_2`, `rcf_2`, `dep_3` and `rcf_3` are empty when that leg has fewer flights. Check `<L>_hops`.

These cells are not missing data, so don't impute them. A check of the file found **no** gaps in steps that should exist, and no values filled in for steps that shouldn't exist.

## Derived measures used in the analysis

These are not columns in the file. They're the definitions used in the dashboard.

| Measure | Definition |
|---|---|
| Leg planned (actual) time | Sum of the `_p` (`_e`) values of every existing step in the leg: RCS + all DEP/RCF + DLV |
| Shipment planned (actual) time | Longest inbound leg time + outbound leg time. Inbound legs run in parallel, so the slowest one sets the pace |
| Delay | Shipment actual time − shipment planned time, in minutes |
| Late | Delay > 0 |

## Notes and differences from the UCI page

- **`nr` runs from 0 to 3942 and skips 619**, giving 3,942 unique values. The UCI page says 1 to 3942.
- **`_hops` is at most 3 in this file.** The UCI page lists a range of 1–4, but only three flight slots exist per leg.
- **The UCI page's "7,932 transport legs" counts only inbound legs.** Adding the 3,942 outbound legs gives 11,874 in total.
- **The original CSV ends with an empty row of commas.** It was dropped in `c2k_data_clean.csv`.
- **Long tail of delays:** 46 shipments are more than 30 days late, and a few are more than 100 days late, which may be recording errors. Use medians, or cap the values, when modeling delay in hours.

## Citation and license

Metzger, A. (2015). *Cargo 2000 Freight Tracking and Tracing* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5559K

The data is licensed under CC BY 4.0. You can share and adapt it with credit.
