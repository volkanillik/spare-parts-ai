# Spare Parts AI: a Parts Planning Agent Team for Automotive After-Sales

An AI system for a (fictional) automotive distributor that aims to **raise parts
availability and stock turnover at the same time**, and to prove it with numbers.

- **ML models** forecast the intermittent demand typical of spare parts and size the stock.
- **LLM agents** (connected to the systems through **MCP** servers) read recall and
  campaign notices, propose dealer-to-dealer transfers and dead-stock actions, and answer
  managers' questions on the KPIs.
- A **digital twin** of the distributor network back-tests every policy against the
  same demand and reports business KPIs: fill rate, turnover, inventory value, dead
  stock, emergency orders and lost sales in ₺.
- Runs on **Google Cloud** (Vertex AI / Gemini, BigQuery, Cloud Run, Looker Studio).
  An Azure comparison is planned.

> Status: 🚧 week 1, business case done, digital twin and baseline running.

## Why this problem

On real car-parts data (2,674 parts), **74.8% of part-months have zero demand** and
**98.8% of parts have intermittent or lumpy demand**. Standard forecasting fails here,
so availability and capital efficiency suffer. See
[docs/01-domain-concepts.md](docs/01-domain-concepts.md).

## Documents

| Doc | Content |
|---|---|
| [01 · Domain concepts](docs/01-domain-concepts.md) | Fill rate, turnover, dead stock, intermittent demand; where AI fits |
| [02 · AI opportunity portfolio](docs/02-ai-opportunity-portfolio.md) | 10 use cases, weighted scoring, MVP choice |
| [03 · Business case and KPIs](docs/03-business-case-and-kpis.md) | KPI tree, value levers, measurement and benefit-realisation plan |
| [04 · Digital twin](docs/04-digital-twin.md) | Simulator design, calibration against real data, baseline KPIs |
| [Decision log](docs/decisions.md) | Key design decisions and trade-offs |

## Roadmap

- [x] Domain concepts, opportunity portfolio, business case
- [x] Real-data check (carparts dataset)
- [x] Digital twin of the distributor network (simulator)
- [x] Baseline policy (min-max) → first KPI table
- [ ] Forecasting (Croston/SBA/TSB, LightGBM) + safety-stock optimisation
- [ ] MCP servers (ERP, forecast, analytics, supplier, documents)
- [ ] Agent team + evaluation suite
- [ ] GCP deployment + Looker Studio KPI dashboard
- [ ] Article: results write-up

## Quick start

```bash
pip install -r requirements.txt
python scripts/fetch_carparts.py   # real carparts data
python scripts/run_baseline.py     # generate the twin + run the P0 baseline
pytest -q
```

## Data

`carparts`: monthly sales of 2,674 car parts (Jan 1998 – Mar 2002), from Hyndman, Koehler,
Ord & Snyder (2008), *Forecasting with Exponential Smoothing*, distributed in the R
package `expsmooth` (GPL-3). The script downloads it; raw data is not stored in this repo.
