# Café Poisson: Discrete-Event Coffee Shop Simulation

A discrete-event simulation (DES) model built in Python for the **Simulation Modelling (Coffee Shop Simulation Hackathon)** course. This project simulates the lunch session (12:00–14:00) of **Café Poisson** to evaluate operational performance, queue dynamics (balking and reneging), and profitability under different staffing and queue-limit configurations.

## My Contribution (Group Project)
* **Role:** Simulation Developer
* **Responsibilities:** Designed and implemented the entire Python simulation codebase (`cafe_model.py`), including the discrete-event scheduling loop, Common Random Numbers (CRN) customer generation, multi-seed replication runner, and paired plan comparison with 95% confidence intervals.

## Project Files
* **Simulation Engine & Experiments:** [cafe_model.py](./cafe_model.py) — Core discrete-event simulation loop, replication runner, and paired plan comparison functions.
* **Technical Documentation & Validation:** [model_notes.md](./model_notes.md) — Detailed system assumptions, queueing theory validation (M/M/1 & M/M/2 Erlang C), Markov property analysis, and experimental results.

## Key Modeling & Statistical Highlights
* **Discrete-Event Architecture:** Uses an event-scheduling approach (`ARRIVAL`, `RENEGE`, `END_SERVICE`) with deterministic tie-breaking rules and First-Come-First-Served (FCFS) queue discipline.
* **Variance Reduction (Common Random Numbers):** Generates customer attributes (arrival gap, order type, service time, and patience) per customer upon creation so alternative operational plans are evaluated against identical customer streams.
* **Verification & Queueing Theory Validation:** Verified against exact analytical formulas for **M/M/1** and **M/M/2 (Erlang C)** queues across 100–200 seeds, alongside edge-case and conservation-of-flow checks.
* **Decision Analysis (95% Confidence Intervals):** Compares alternative staffing (`3 baristas`) and capacity (`max_queue = 4`) policies against the baseline (`2 baristas, max_queue = 8`) across 40 replications using paired differences.

## How to Run
Ensure you have Python 3.10+ with `numpy` and `pandas` installed, then run:
```bash
python cafe_model.py
