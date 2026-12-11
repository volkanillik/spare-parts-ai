# Decision Log

Short records of the important design decisions: what was decided, why, and what
was rejected.

## D-001 · Domain: automotive after-sales spare parts
- **Decision:** Build for a fictional automotive distributor's parts operation.
- **Why:** Parts is a profit and cash-flow lever with clear, well-known KPIs (fill rate,
  turnover, dead stock). The results can be stated in ₺ and in business language.
- **Rejected:** Generic customer-support chatbot (crowded, weak business KPIs);
  warranty audit first (data owned by several teams, see doc 02).

## D-002 · ML for numbers, LLM agents for orchestration, text and explanation
- **Decision:** Forecasts and stock levels come from statistical and ML models and from
  optimisation. LLM agents choose and run the tools, read unstructured notices, handle
  exceptions and explain recommendations.
- **Why:** LLMs are not reliable numeric forecasters, and they are costly at 5,000+ parts.
  Using each tool for what it is good at gives better results and is easier to defend.
- **Consequence:** The evaluation checks that every number an agent states can be traced
  back to a tool output or to the database.

## D-003 · Evaluation on a digital twin + real public data
- **Decision:** Simulate a distributor network with known future demand to back-test
  policies, and validate forecasting methods on the real `carparts` dataset.
- **Why:** Real distributor data is confidential. A simulator gives exact ground truth,
  so every policy can be measured on the same demand. The real dataset keeps the
  forecasting results honest.
- **Limitation (stated openly):** Business KPIs come from simulation. In a real
  roll-out they would be confirmed in a pilot.

## D-004 · Fictional company, no real brands or data
- **Decision:** "OtoNova" and all of its data are invented.
- **Why:** This avoids implying access to confidential data or speaking for a real company.
