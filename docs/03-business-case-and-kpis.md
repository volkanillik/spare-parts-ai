# 03 · Business Case, KPI Tree and Benefit Realisation

> All figures on this page describe the **fictional** distributor *OtoNova*. They are
> **illustrative assumptions** that show the method. They are not industry benchmarks.
> Once the simulator runs, the baseline and the results are replaced by back-test
> numbers (see "Measurement plan").

## 1. KPI tree

```
Parts business value
├── Gross profit from parts
│   ├── Fill rate (line, first pick)  ── lost sales avoided
│   ├── Emergency (VOR) order rate    ── freight premium avoided
│   └── Gross margin %                ── (phase 2: pricing)
└── Working capital
    ├── Inventory value / turnover / days of inventory
    └── Dead & slow-moving stock %

Leading indicators (move before the outcomes)
├── Forecast quality: MASE, bias, achieved vs. target service level
├── Planner acceptance rate of AI recommendations   ── adoption
└── Data quality: share of parts with clean supersession chains

Guardrails (must NOT get worse)
├── Fill rate of A-class parts
├── Dealer complaints / backorder age
└── AI operating cost per recommendation
```

## 2. Illustrative baseline (fictional OtoNova)

| Parameter | Value | Note |
|---|---|---|
| Annual parts cost of goods sold (COGS) | 1,200 M₺ | assumption |
| Average inventory value | 300 M₺ | → turnover 4.0, ~91 days of inventory |
| Line fill rate | 88% | assumption |
| Dead stock (no movement in 12 months) | 15% of inventory | 45 M₺ |
| Emergency orders per year | 20,000 | assumption |
| Extra cost per emergency order | 1,500 ₺ | air freight and handling premium |
| Inventory carrying cost | 25% of value per year | capital, storage, obsolescence |
| Parts gross margin | 30% | → revenue ≈ 1,714 M₺ |
| Unfilled demand that is lost (not backordered) | 30% | assumption, hard to measure |

## 3. Value levers and formulas

| Lever | Formula | Example target | Annual value |
|---|---|---|---|
| A. Lower inventory at the same fill rate | Δinventory × carrying-cost rate | −10% inventory (30 M₺) | **7.5 M₺/yr** + 30 M₺ one-off cash |
| B. Higher fill rate | Δfill rate × revenue × lost-share × margin | +3 pp | **4.6 M₺/yr** |
| C. Fewer emergency orders | Δorders × premium | −20% (4,000 orders) | **6.0 M₺/yr** |
| D. Dead-stock actions | counted inside A | — | no double counting |
| E. AI operating cost | LLM + cloud + maintenance | measured in the evaluation | (−) |

**Illustrative total:** ≈ 18 M₺ per year plus 30 M₺ of released cash, before AI costs.

A and B are **alternatives on the trade-off curve**: the same improvement can be taken as
less stock or as better availability. The simulator reports the whole curve, so
management can choose the point.

## 4. Sensitivity (to be filled by `scripts/business_case.py`)

The weakest assumptions are the lost-sales share and the emergency-order premium.
The business case is reported for low, base and high values of each, so the decision
does not depend on a single guess:

| Scenario | Lost-sales share | Emergency premium | Annual value |
|---|---|---|---|
| Low | 10% | 750 ₺ | _tbd_ |
| Base | 30% | 1,500 ₺ | _tbd_ |
| High | 50% | 2,500 ₺ | _tbd_ |

## 5. Measurement plan (how the project proves value)

1. **Back-test on the digital twin.** Simulate 24 months of demand. The first 12 are
   history; the next 12 run with each policy. Every policy sees the same demand, so the
   comparison is fair.
2. **Policies compared:**
   - P0: min-max rules (the baseline most parts teams start from)
   - P1: P0 + better forecasts (Croston/TSB/LightGBM)
   - P2: P1 + optimised safety stock per ABC/XYZ class
   - P3: P2 + agent team (event-aware demand, network transfers, dead-stock actions)
3. **Real-data check.** Forecasting methods are also evaluated on the public carparts
   dataset, so the forecasting claims do not rest only on synthetic data.
4. **Reported for every policy:** fill rate, turnover, inventory value, dead stock %,
   emergency orders, lost sales ₺, AI cost, plus the fill-rate vs. inventory-value curve.

## 6. Benefit-realisation plan (what would happen in a real roll-out)

| Phase | What | KPI owner | Review |
|---|---|---|---|
| Pilot | 1 warehouse + 5 dealers, recommendations need approval | Parts planning manager | Weekly |
| Scale | All dealers; auto-approve low-value, low-risk lines | After-sales director | Monthly |
| Sustain | KPI dashboard, model monitoring, quarterly re-tuning | Digital transformation office | Quarterly |

**Adoption KPIs:** recommendation acceptance rate, override rate and its reasons,
weekly active planners. A low acceptance rate is a signal to fix the model or the
explanation, not a reason to force adoption.
