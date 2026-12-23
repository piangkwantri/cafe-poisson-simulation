# Café Poisson: Discrete-Event Coffee Shop Simulation

A discrete-event simulation (DES) model built in Python for the **Simulation Modelling (Coffee Shop Simulation Hackathon)** course. This project simulates the lunch session (12:00–14:00) of **Café Poisson** to evaluate operational performance, queue dynamics (balking and reneging), and profitability under different staffing, queue-limit and closing-time policies.

## My Contribution

### Group project
* **Role:** Simulation Developer
* **Responsibilities:** Designed and implemented the entire Python simulation codebase (`cafe_model.py`), including the discrete-event scheduling loop, Common Random Numbers (CRN) customer generation, multi-seed replication runner, and paired plan comparison with 95% confidence intervals.

### Individual extension: closing-rush challenge
* **`challenge_model.py` is entirely my own work.** I designed, implemented, ran and analysed it independently after the group project; no other team member contributed to this file or its results.
* Extended the base model with a time-varying arrival rate, an overtime cost and three closing rules, then compared the plans with paired 95% confidence intervals and produced the result graph.

## Project Files
* **Simulation Engine & Experiments:** [cafe_model.py](./cafe_model.py) — Core discrete-event simulation loop, replication runner, and paired plan comparison functions.
* **Technical Documentation & Validation:** [model_notes.md](./model_notes.md) — System assumptions, queueing theory validation (M/M/1 & M/M/2 Erlang C), Markov property analysis, and experimental results.
* **Closing-Rush Challenge (individual):** [challenge_model.py](./challenge_model.py) — Modified copy of the model; every change is marked with `CHALLENGE` in the code.
* **Challenge Result Graph:** [profit_difference.png](./profit_difference.png)

## Key Modeling & Statistical Highlights
* **Discrete-Event Architecture:** Uses an event-scheduling approach (`ARRIVAL`, `RENEGE`, `END_SERVICE`) with deterministic tie-breaking rules and First-Come-First-Served (FCFS) queue discipline.
* **Variance Reduction (Common Random Numbers):** Generates customer attributes (arrival gap, order type, service time, and patience) per customer upon creation so alternative operational plans are evaluated against identical customer streams.
* **Verification & Queueing Theory Validation:** Verified against exact analytical formulas for **M/M/1** and **M/M/2 (Erlang C)** queues across 100–200 seeds, alongside edge-case and conservation-of-flow checks.
* **Decision Analysis (95% Confidence Intervals):** Compares alternative staffing (`3 baristas`) and capacity (`max_queue = 4`) policies against the baseline (`2 baristas, max_queue = 8`) across 40 replications using paired differences.

## Baseline Results (40 paired lunches)

| Plan | Mean profit (THB) | Difference vs base | 95% CI of difference |
|---|---:|---:|---|
| 2 baristas, queue limit 8 (base) | 3,665.5 | – | – |
| 3 baristas | 3,656.5 | −9.0 | [−96.3, 78.3] |
| 2 baristas, queue limit 4 | 3,576.5 | −89.0 | [−119.3, −58.7] |

* **A third barista does not clearly pay off:** the interval includes 0, so the extra 240 THB staff cost is not clearly recovered by extra sales.
* **Cutting the queue limit to 4 lowers profit** by roughly 59–119 THB per lunch, because more customers leave without buying.

## Challenge: Rush Before the Afternoon Break (Individual Work)

### Scenario
* **Closing rush:** from minute 100 (13:40) until closing, customers arrive 1.4× faster (30 → 42 per hour).
* **Overtime:** both baristas stay until the last accepted drink is finished, at 25 THB per minute each after 14:00.
* **Closing rules from minute 110 (13:50):**
  * **Plan A:** accept every customer until closing (current practice)
  * **Plan B:** stop taking all new orders
  * **Plan C:** stop taking specialty (complex) orders only; classic orders are still accepted

### How it was modelled
* **Time-varying arrivals:** exponential gaps are drawn at the normal rate, then the time axis after minute 100 is compressed by the multiplier, which raises the arrival rate there by exactly 1.4×. A gap that crosses minute 100 is split correctly.
* **Fair comparison:** all three plans run on the same 40 seeds (CRN), so each plan faces identical customers and the paired differences isolate the effect of the closing rule.
* **Decision rule:** pick the highest mean profit; if another plan's paired 95% CI includes 0, the plans cannot be told apart, so choose the one that loses fewer customers.

### Results

![Paired difference in daily profit of Plan B and Plan C compared with Plan A, with 95% confidence intervals](profit_difference.png)

| Plan | Mean profit (THB) | Overtime cost (THB) | Customers lost per day | Difference vs Plan A | 95% CI of difference |
|---|---:|---:|---:|---:|---|
| A: accept everyone | 3,338.5 | 370.0 | 4.7 | – | – |
| B: stop all orders | 3,214.1 | 23.4 | 11.5 | −124.3 | [−213.7, −35.0] |
| C: stop specialty only | 3,372.7 | 73.3 | 8.0 | +34.2 | [−51.7, 120.1] |

### Recommendation: keep Plan A
* **Plan B is clearly worse:** it almost removes overtime, but turns away about 7 customers a day and loses around 124 THB of profit.
* **Plan C cannot be told apart from Plan A:** its +34 THB is within the noise (the interval includes 0), while it loses about 3 more customers per day.
* **Paying overtime is worth it:** the extra sales during the rush cover the ~370 THB overtime cost, so the café should keep serving everyone until closing.

## How to Run
Ensure you have Python 3.10+ with `numpy`, `pandas` and `matplotlib` installed, then run:
```bash
python cafe_model.py        # baseline model and plan comparison
python challenge_model.py   # closing-rush challenge: prints the results,
                            # saves plan_comparison.csv and profit_difference.png
```
