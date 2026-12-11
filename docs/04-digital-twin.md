# 04 · Digital Twin of the OtoNova Parts Network

The simulator (`src/sparesim`) recreates three years of a fictional distributor week by
week. Because it generates the true demand, every replenishment policy can be run on
**exactly the same demand** and compared fairly.

## What is simulated

| Element | How |
|---|---|
| Catalogue | 2,000 parts + 60 new part numbers from supersessions, in 9 categories (filters, brakes, batteries, climate, engine, body, ...) with category-specific cost, demand rate, order size and seasonality |
| Network | 1 central warehouse, 30 dealers of different sizes (log-normal) |
| Demand | Poisson order lines per part × dealer × week; heavy-tailed rates between parts; seasonality (batteries in winter, climate in summer); yearly trend; geometric order quantities |
| Supersession | The old part number stops selling at week *t*; the new number starts at *t* with no history |
| Campaigns / recalls | 10 demand spikes (3 in history, 7 in the test year). Each has a **Turkish technical notice** published 3–6 weeks earlier. There are also 8 distractor notices that do **not** change demand. This is the ground truth for the event-detection agent. |
| Lead times | Central → dealer 1 week; supplier → central 2–10 weeks with 25% variability |
| Service | Dealer stock first (first-pick), then next-day delivery from central (24h fill), then an emergency order for off-road cars, otherwise a lost sale or a backorder |

**Time split:** weeks 0–103 are history (policies learn from them), weeks 104–155 are the
test year (KPIs are measured only here).

## Calibration against real data

The demand rates were tuned so the network-level demand profile is close to the real
carparts dataset (doc 01):

| Statistic (monthly buckets) | Real carparts | OtoNova twin |
|---|---|---|
| Part-months with zero demand | 74.8% | 66.8% |
| Intermittent + lumpy parts | 98.8% | 69.5% |
| Smooth parts | 0.1% | 10.8% |

The twin is slightly *less* intermittent than carparts, because it aggregates 30 dealers.
At dealer level, demand is far sparser. This is the right regime for the problem, and
the conclusions are not tuned to an unrealistically easy case.

## Baseline result: P0 min-max

`python scripts/run_baseline.py` (seed 42):

| KPI | P0 min-max |
|---|---|
| Fill rate within 24h | 82.1% |
| Dealer first-pick fill rate | 33.3% |
| Stock turnover | 1.56 (233 days) |
| Average inventory value | 30.6 M₺ |
| Dead stock (no movement for 12 months) | 30.4% |
| Emergency order lines | 1,466 |
| Lost gross margin | 1.29 M₺ |
| Fill rate on campaign parts | **16.0%** |

What the baseline shows:
- **A third of the stock does not move.** Min-max keeps old demand in its average and keeps
  stock for superseded or declining parts.
- **Campaigns are invisible to it.** A moving average reacts only after the spike has started.
  This is the gap the event-aware agent is designed to close.

## Known simplifications
- A line is filled only in full (no partial shipments).
- No dealer-to-dealer transfers in P0 (that is a later policy).
- Supplier capacity is unlimited; prices are constant.
- The economics are assumptions (see doc 03).
