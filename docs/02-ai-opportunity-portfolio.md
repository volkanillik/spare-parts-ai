# 02 · AI Opportunity Portfolio and Prioritisation

**Setting:** *OtoNova*, a fictional automotive distributor with a central parts warehouse
and a network of 30 authorised dealers. The company and all of its data are fictional.

The question a digital-transformation lead has to answer first is not "how do we build
an agent?" but **"which problem is worth solving first, and how will we know it worked?"**

## 1. Candidate use cases (after-sales and parts)

| # | Use case | Problem today | Main KPI it moves | AI technique |
|---|---|---|---|---|
| U1 | **Intermittent-demand forecasting and replenishment** | Min-max rules tuned by hand; most parts have mostly-zero demand | Fill rate ↑, turnover ↑ | Croston/TSB, LightGBM, inventory optimisation |
| U2 | **Event-aware demand** (recalls, service campaigns, model launches) | Planners learn about a campaign late, which causes stock-outs | Stock-outs and emergency orders ↓ | LLM reads notices → structured demand events |
| U3 | **Dealer-network stock balancing** | One dealer has excess while another places an emergency order | Emergency orders ↓, dead stock ↓ | Optimisation + agent explains and proposes transfers |
| U4 | **Dead and slow-moving stock actions** | Capital locked in parts that do not move | Dead stock % ↓, cash ↑ | Ageing analytics + agent proposes campaign, return or scrap |
| U5 | **Parts-manager copilot** (NL analytics + weekly executive summary) | Questions need an analyst and Excel; reports are slow | Decision speed, analyst hours | Text-to-SQL agent on the KPI warehouse |
| U6 | Parts pricing optimisation | Prices set by fixed mark-up; competitors and elasticity ignored | Gross margin ↑ | Elasticity models + agent for scenarios |
| U7 | Warranty-claim audit | Manual checks; invalid claims slip through | Recovered ₺, processing time ↓ | Multi-agent rule and RAG checks |
| U8 | Service-advisor quote copilot | Slow, inconsistent quotes from symptoms | Quote time ↓, first-time fix ↑ | RAG over service manuals |
| U9 | Parts master-data and supersession quality | Broken supersession chains split demand history | Forecast accuracy ↑ (an enabler) | LLM + rules for data cleansing |
| U10 | Telematics-driven proactive service (IoT) | Service demand is reactive | Service visits ↑, parts demand visibility ↑ | Predictive maintenance on telematics |

## 2. Scoring method

Each use case is scored from 1 to 5 on five criteria. The weights reflect what a parts
organisation cares about in a first AI initiative: quick, measurable value at low risk.

| Criterion | Weight | Question |
|---|---|---|
| Business value | 35% | How much can it move fill rate, turnover, ₺ margin or cash? |
| Measurability | 20% | Can we prove the effect with numbers before a full roll-out? |
| Data readiness | 20% | Is the data already in ERP or easy to get? |
| Technical feasibility | 15% | Can a small team deliver an MVP in about 4–6 weeks? |
| Adoption risk (inverted: 5 = low risk) | 10% | Will planners and dealers accept it, and is a mistake reversible? |

> These scores are **reasoned judgements for a fictional company**, not measured facts.
> In a real organisation they would be filled in during workshops with the parts,
> after-sales, finance and IT teams.

## 3. Scores

| # | Use case | Value | Measurable | Data | Feasible | Adoption | **Weighted** |
|---|---|---|---|---|---|---|---|
| U1 | Forecasting and replenishment | 5 | 5 | 4 | 4 | 4 | **4.55** |
| U4 | Dead-stock actions | 4 | 4 | 5 | 5 | 4 | **4.35** |
| U3 | Network stock balancing | 4 | 5 | 4 | 4 | 4 | **4.20** |
| U2 | Event-aware demand | 4 | 4 | 3 | 4 | 4 | **3.80** |
| U6 | Pricing optimisation | 5 | 3 | 3 | 3 | 2 | **3.60** |
| U5 | Parts-manager copilot | 3 | 3 | 4 | 4 | 5 | **3.55** |
| U7 | Warranty-claim audit | 4 | 4 | 3 | 3 | 3 | **3.55** |
| U9 | Master data / supersession | 3 | 3 | 4 | 4 | 5 | **3.55** |
| U10 | Telematics proactive service | 4 | 2 | 2 | 2 | 3 | **2.80** |
| U8 | Service-advisor quote copilot | 3 | 2 | 2 | 3 | 3 | **2.60** |

Weighted score = 0.35·Value + 0.20·Measurable + 0.20·Data + 0.15·Feasible + 0.10·Adoption.

## 4. Value / effort view

```
 High value │  U6 (pricing)          U1 ★  U4 ★  U3 ★
            │  U7 (warranty)         U2 ★
            │  U10 (telematics)
            │                        U5 ★  U9
  Low value │  U8
            └─────────────────────────────────────────
              Hard to deliver / measure      Easy to deliver / measure
```
★ = included in the MVP

## 5. Decision: the MVP is a "Parts Planning Agent Team"

U1, U2, U3, U4 and U5 **share the same data** (stock, demand, orders, parts master)
and **move the same two headline KPIs** (fill rate and turnover). Building them as one
programme on one platform is cheaper than building them one by one. Each one becomes
an agent that is added step by step:

| Release | Scope | Success criterion (measured on the simulator back-test) |
|---|---|---|
| R1 | U1 forecasting + replenishment vs. min-max baseline | Fill rate ↑ **or** inventory value ↓ at equal fill rate |
| R2 | + U3 network balancing + U4 dead-stock actions | Emergency orders ↓, dead stock % ↓ |
| R3 | + U2 event-aware demand | Stock-outs on campaign parts ↓ |
| R4 | + U5 manager copilot | Answer accuracy ≥ target; 100% of numbers traceable to data |

**Why is U5 in the MVP although U6 scores slightly higher?** Scores rank use cases one
by one, but U5 runs on the same KPI warehouse the other agents already produce, so its
extra cost is small. It is also the part managers touch every day, which makes it the
main driver of adoption.

**Why not pricing (U6) first?** It has high value, but price changes are visible to
customers and dealers and hard to reverse, and the effect is hard to measure without
live A/B tests. It is a strong next phase once trust in the platform exists.

**Why not warranty audit (U7) first?** It needs warranty, labour and telematics data
that are usually owned by different teams. That makes data readiness lower for a
first initiative.

**Backlog / phase 2:** U9 (an enabler that improves U1), U6, U7. Then the platform is
reused for **pharma distribution** (expiry-aware FEFO stock, market profitability).
