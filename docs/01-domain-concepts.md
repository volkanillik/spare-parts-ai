# 01 · Domain Concepts: Automotive After-Sales Spare Parts

This page explains the business concepts the project is built on. Each concept has
the Turkish term, because the people who run spare parts in Türkiye use those words.

## Why spare parts matter

In an automotive distributor, new-vehicle sales go up and down with the economy,
exchange rates and campaigns. After-sales parts demand follows the **vehicle parc**
(the number of vehicles on the road and their age), so it is steadier and usually
carries higher margins. That makes the parts business a key profit and cash-flow lever.

The parts manager is judged on two numbers that pull against each other:

> **Fill rate** (can we serve the order from stock right now?) vs.
> **Stock turnover** (how hard is the money tied up in stock working?)

More stock gives better fill rate and worse turnover. Less stock does the reverse.
The goal of this project is to **move the trade-off curve itself**: more availability
for the same stock investment, or the same availability with less stock.

## Glossary

| Concept | Türkçe | Definition / formula | Why it matters |
|---|---|---|---|
| Fill rate (line fill rate) | Bulunabilirlik / ilk seferde karşılama oranı | Order lines served immediately from stock ÷ all order lines | Main customer KPI. A missing part keeps a car waiting in the workshop. |
| Stock turnover | Stok devir hızı | Annual cost of goods sold ÷ average inventory value | Shows how efficiently capital is used. |
| Days of inventory (DIO) | Stok gün sayısı | 365 ÷ turnover | Same idea as turnover, expressed in days. |
| Dead / slow-moving stock | Ölü / yavaş dönen stok | Parts with no movement in the last 12 (or 24) months, as a share of inventory value | Locked capital, write-off risk. |
| Emergency / VOR order | Acil sipariş (araç yolda kaldı) | Urgent order for a vehicle-off-road case, often air freight | Expensive, and it hurts customer satisfaction. |
| Lost sales | Kayıp satış | Demand that left because the part was not available | Hidden cost: it does not appear in ERP unless it is tracked. |
| Service level (cycle) | Servis seviyesi | Probability of no stock-out during a replenishment cycle | Target used to size safety stock. |
| Safety stock | Emniyet stoku | Extra stock held against demand and lead-time uncertainty | The main lever between fill rate and turnover. |
| Reorder point (ROP) | Yeniden sipariş noktası | Expected demand during lead time + safety stock | When to order. |
| Lead time | Tedarik süresi | Time from order to receipt | Longer or more variable lead time needs more safety stock. |
| Supersession | Parça numarası değişimi (muadil/yeni numara) | A part number replaced by a newer one | Splits demand history across part numbers. A classic data-quality trap. |
| Lateral transshipment | Bayiler arası transfer | Moving stock from a dealer with excess to one with a shortage | Cheaper than an emergency order, and it frees dead stock. |
| ABC classification | ABC sınıflandırması | Parts ranked by annual value (A ≈ top 80% of value) | Different service-level targets per class. |
| XYZ classification | XYZ sınıflandırması | Parts ranked by demand variability | Decides which forecasting method fits. |
| Intermittent demand | Kesikli talep | Many periods with zero demand, then occasional sales | Standard forecasting methods fail on it. |

## The key fact: spare-parts demand is mostly zeros

We checked the public **carparts** dataset (Hyndman et al., 2,674 real car parts,
51 months of sales):

- **74.8%** of all part-months have **zero** demand.
- Using the Syntetos–Boylan classification (ADI = 1.32, CV² = 0.49 cut-offs):

| Demand pattern | Share of parts | What it means |
|---|---|---|
| Intermittent | 82.5% | Rare sales of fairly stable size |
| Lumpy | 16.3% | Rare sales of very variable size, the hardest class |
| Smooth / erratic | 0.1% | Regular demand, where "normal" forecasting works |
| No usable history | 1.1% | Too few sales to classify |

This is why a simple moving average, or a model tuned for retail demand, gives poor
results on spare parts. The project uses methods designed for this pattern
(Croston, SBA, TSB) and compares them with ML (LightGBM) and simple baselines.

Reproduce with `python scripts/fetch_carparts.py`.

## Where AI fits, and where it does not

| Task | Right tool | Why |
|---|---|---|
| Demand forecasting | Statistical models and ML (Croston/TSB, LightGBM) | Numeric patterns. An LLM would be slower, costlier and worse here. |
| Safety stock and reorder points | Inventory math and optimisation | Closed-form formulas or simulation |
| Reading recall and campaign notices, then adjusting the affected parts | **LLM agent** | Unstructured text to structured demand events |
| Choosing which tool or model to run for each part, and handling exceptions | **LLM agent** | Orchestration and judgement across tools |
| Suggesting dealer-to-dealer transfers or dead-stock actions with a rationale | Optimisation + **LLM agent** for the explanation | Planners need to trust and approve the recommendation |
| "Why did fill rate drop in brake parts this month?" | **LLM agent** using text-to-SQL on the KPI warehouse | Natural-language analytics for managers |

Design rule: **numbers come from models and the database, never from the LLM.**
The agents call tools to get the numbers, and the evaluation checks that every number
in an agent's answer matches the data.
