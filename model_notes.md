# Model Notes: Café Poisson Simulation (GROUP_08)

**Course:** SCIM211 Simulation Modelling, Coffee Shop Simulation Hackathon

**Members:** Natchaya Sokpha 6805794, Piangkwan Tripornkig 6805802, Natnicha Jaroenlapnopparat 6805823

**Files in this folder:** `cafe_model.py`, `model_notes.md`, `AI_USE.md`

---

## 1. System description

We simulate the **lunch session (12:00-14:00) of Café Poisson**. Time is in minutes: `t = 0` is 12:00 and `t = 120` is 14:00. Two baristas serve customers from **one first-come-first-served (FCFS) line**.

**How a customer moves through the café**

1. The customer arrives at a random time.
2. If a barista is free, service starts at once (waiting time 0).
3. If all baristas are busy and `max_queue` people are already waiting, the customer **balks** (leaves at once, lost sale).
4. Otherwise the customer joins the line.
5. While waiting, the customer either reaches the front and is served, or runs out of patience first and **reneges** (leaves, lost sale).

At `t = 120` the door closes: no new customers arrive, customers being served finish, and customers still waiting may still renege.

| Concept | In our café |
|---|---|
| Temporary entity | Customer (order type, service time, patience) |
| Resource | Barista (identical, number set by `n_baristas`) |
| Queue | One FCFS line, at most `max_queue` waiting |
| Events | `ARRIVAL`, `RENEGE` (patience runs out), `END_SERVICE` |
| State variables | Clock, list of waiting customers, number of free baristas |
| Random inputs | Interarrival gap, order type, service time, patience |

**Events.** Service start is not a separate scheduled event: it happens immediately, at the same clock time, whenever a barista is free and a customer is available (at an arrival or at an end of service). If two events have the same time, the order is `END_SERVICE`, then `RENEGE`, then `ARRIVAL`.

**Why discrete-event simulation.** The state changes only when a customer arrives, a drink is finished, or patience runs out. Between these moments nothing changes, so the simulation **jumps from one event to the next** (the event-scheduling approach from Lab 5). The event loop takes the event with the smallest time and updates the state:

- **`ARRIVAL`:** if a barista is free, service starts and an `END_SERVICE` event is scheduled. Otherwise the customer balks if the line is full, or joins the line and a `RENEGE` event is scheduled for arrival time plus patience.
- **`RENEGE`:** if the customer is still in the line, they are removed and counted as reneged. Otherwise nothing happens.
- **`END_SERVICE`:** the barista becomes free. If someone is waiting, the next customer (chosen by `choose_next`) starts service, their `RENEGE` event is cancelled, and a new `END_SERVICE` is scheduled.

The loop stops when the event list is empty.

---

## 2. Input assumptions

All values come from `config`; nothing is hard-coded. Baseline values are from the project handout (not estimated from data).

| Input | Assumption | Config key | Baseline | Unit |
|---|---|---|---|---|
| Arrivals | Poisson process: independent Exponential gaps with mean `60 / rate` | `arrival_rate_per_hour` | 30 | customers/hour |
| Arrival window | New customers only in `[0, run_minutes)` | `run_minutes` | 120 | minutes |
| Order type | Classic with probability p, else specialty, independent per customer | `simple_order_probability` | 0.45 | probability |
| Service time (classic) | Exponential | `mean_service_simple` | 2 | minutes (mean) |
| Service time (specialty) | Exponential | `mean_service_complex` | 4 | minutes (mean) |
| Patience | Uniform from 0.5 m to 1.5 m, where m is the mean | `mean_patience` | 10 (so 5 to 15) | minutes |
| Queue limit | Counts waiting customers only, not those in service | `max_queue` | 8 | customers |
| Baristas | Identical, present for the whole session | `n_baristas` | 2 | baristas |
| Prices | Fixed per drink type | `price_simple`, `price_complex` | 85, 120 | baht |
| Ingredient costs | Fixed per drink type | `cost_simple`, `cost_complex` | 25, 40 | baht |
| Staffing cost | Paid for the full scheduled session | `barista_cost_per_hour` | 120 | baht/barista/hour |

`mean_patience = None` means customers never renege. `max_queue = None` means no limit.

**Other assumptions**

- Gaps, order types, service times and patience are independent of each other.
- A barista works on one customer at a time and never takes a break.
- Patience only counts time **before service starts**. Once service starts, the customer stays.
- A lost customer (balked or reneged) produces no revenue and no ingredient cost.
- Staffing cost is `n_baristas * barista_cost_per_hour * run_minutes / 60`, even if the last drink finishes after the door closes.
- One `numpy.random.default_rng(seed)` per replication. Each customer's random attributes are drawn when the customer is created, so two plans run with the same seed see **exactly the same customers** (common random numbers). The same seed gives the same numbers (Lab 2), so any result can be repeated.

---

## 3. How the queue operates

- **Discipline:** FCFS. A free barista serves the customer who has waited longest, chosen by one small function (`choose_next`) so the rule can be changed quickly.
- **Joining:** an arrival who finds a free barista is served at once. If none is free and the line is full, the arrival balks. Otherwise the arrival joins the back of the line.
- **Leaving:** a customer in the line reneges if service has not started by `arrival time + patience`. When service starts, the patience event is cancelled.
- **End of session:** the simulation continues until every accepted customer has finished and every waiting customer has been served or has reneged.
- **Not included:** barista breaks or part-time baristas, priority customers, rush hour (constant arrival rate), groups arriving together, line-switching, returning customers, promotions, equipment breakdowns.

---

## 4. Outputs and units

Every replication returns one dictionary; `run_replications` returns a DataFrame with one row per seed.

| Output | Meaning | Unit |
|---|---|---|
| `run_minutes` | Arrival horizon from config | minutes |
| `finish_time` | Later of `run_minutes` and the last completion | minutes |
| `n_arrivals` | All customers who arrived | customers |
| `n_served` | Customers who completed service | customers |
| `n_balked` | Turned away because the line was full | customers |
| `n_reneged` | Left the line because patience ran out | customers |
| `n_lost` | `n_balked + n_reneged` | customers |
| `n_served_simple`, `n_served_complex` | Completed classic and specialty orders | customers |
| `mean_wait`, `p90_wait`, `max_wait` | Arrival to **start** of service, served customers only (`p90_wait` uses `np.percentile(waits, 90)`) | minutes |
| `throughput_per_hour` | `n_served / (run_minutes / 60)` | customers/hour |
| `utilisation` | Total busy time / `(n_baristas * finish_time)` | fraction (0 to 1) |
| `revenue` | Price of every completed order | baht |
| `total_cost` | Ingredient cost of completed orders + staffing cost | baht |
| `profit` | `revenue - total_cost` | baht |

The counts must balance: `n_arrivals = n_served + n_lost`, `n_lost = n_balked + n_reneged`, `n_served = n_served_simple + n_served_complex`. If nobody is served, all waiting measures are `0.0`. Waiting time exists only for served customers; customers who balk or renege are counted as lost. `utilisation` divides by `finish_time` because baristas may keep working after the door closes.

**Hand check of the money outputs (baseline config, seed 42).** The run served 24 classic and 36 specialty orders.

- Revenue = 24 x 85 + 36 x 120 = **6,360 baht**
- Ingredient cost = 24 x 25 + 36 x 40 = 2,040 baht; staffing cost = 2 x 120 x 2 = 480 baht; total cost = **2,520 baht**
- Profit = 6,360 - 2,520 = **3,840 baht**

These match `simulate_cafe`. For orientation, the normal café (seeds 1 to 40) gives on average about 58 customers served, 3.5 lost, a mean wait of 1.9 minutes, utilisation 0.72, and a profit of about 3,666 baht per lunch.

---

## 5. Verification and validation checks

All checks use fixed seeds, so the results can be reproduced. *Verification* asks "does the code do what we intended?" (Checks 1 to 3). *Validation* asks "does the model behave like the real thing?" We have no real café data, so Checks 4 and 5 compare with **exact queueing theory**. The formulas exist only for simple queues, so we switch off reneging and the queue limit. The long run (2,000 minutes) makes the effect of the empty start small.

**Check 1: Counts balance.** Over 200 seeds (0 to 199), the three identities in Section 4 held every time, and no served customer waited longer than `1.5 * mean_patience`. *Passed.*

**Check 2: Reproducibility.** Seed 7 run twice gave identical results, seed 7 and seed 8 gave different results, and `config` was unchanged. *Passed.*

**Check 3: Edge cases.**
- Rate 0 (seed 1): no customers, waits `0.0`, profit equals minus the staffing cost, 480 baht.
- `max_queue = 0` with 1 barista (seeds 0 to 49): nobody reneges, `max_wait` is 0, some customers are served and some balk.
- Only classic (p = 1) or only specialty (p = 0): the other drink is never served (seeds 0 to 19).
- `mean_patience = None` and `max_queue = None`: nobody is lost (seeds 0 to 19).

*Passed.*

**Check 4: M/M/1 theory.** 1 barista, lambda = 12 customers/hour, mean service 3 minutes (mu = 20 per hour), no renege, no queue limit, 2,000 minutes, 100 seeds (0 to 99). Utilisation rho = 12 / 20 = 0.6. Theory: Wq = rho / (mu - lambda) = 0.6 / 8 hours = **4.50 minutes**. Simulation: **4.43 minutes**, 95% CI [4.11, 4.74], which contains the theory value. *Passed.*

**Check 5: M/M/2 theory (Erlang C).** 2 baristas, lambda = 30 per hour, mean service 2 minutes (mu = 30 per hour each), no renege, no queue limit, 2,000 minutes, 100 seeds (0 to 99). Offered load a = 1 and rho = 0.5. P(wait) = [(a^2 / 2!) / (1 - rho)] / [1 + a + (a^2 / 2!) / (1 - rho)] = 1 / 3. Wq = P(wait) / (2 mu - lambda) = (1/3) / 30 hours = **0.667 minutes**, and utilisation = **0.500**. Simulation: **0.667 minutes**, 95% CI [0.641, 0.694], utilisation **0.502**. *Passed.*

**Bugs found and fixed.**
- With `max_queue = 0`, customers were turned away even when a barista was free. A customer who finds a free barista must always be served.
- Leftover patience events of customers already being served pushed `finish_time` too late, making `utilisation` too low. Now the patience event is cancelled when service starts.

**Check 6: Course readiness checker.** We ran `check_cafe_submission.py` on the final `cafe_model.py` on 5 November 2026. Run by Natnicha Jaroenlapnopparat. *Result: PASS.*

---

## 6. Is the model a Markov chain?

**No, not if the state is only "how many customers are in the system".**

A process is *Markov* if, given the present state, the past gives no extra information about the future (Lab 6). A distribution is *memoryless* if the remaining wait does not depend on the time already waited. Exponential distributions are memoryless; a Uniform is not: a customer with patience between 5 and 15 minutes who has already waited 14 minutes will certainly leave within a minute.

- Poisson arrivals and Exponential service times are memoryless (once we know the order type), so they are fine.
- **Uniform patience breaks the Markov property.** A customer who has waited 9 minutes is much more likely to leave soon than one who just joined, so the number of people in line is not enough.
- The **fixed closing time** (arrivals stop at minute 120) makes the model depend on the clock too.

To make it Markov the state would need: (1) the number of free baristas and the order type of each customer in service; (2) the order types of the customers in line, in order; (3) how long **each waiting customer has already waited** (or their remaining patience); (4) the clock time. This is a large state, not a small transition-matrix chain like the loyalty model in Lab 6. If patience were Exponential (or customers never reneged) and arrivals never stopped, items 1 and 2 would be enough and the model would be a continuous-time Markov chain.

---

## 7. Main limitation

The model uses the distributions given in the project brief: Exponential service times, Uniform patience, and Poisson arrivals at a **constant** rate. These are assumptions, **not distributions fitted to real café data**. In a real café, customers often come in a rush (for example around 12:30), and a rush would make the line longer than our model predicts. Our recommendations (for example, whether a third barista pays off) depend on how long the lines get, so if real service times are more variable or arrivals are uneven, real lines would be longer and more customers would be lost than the model shows.

---

## 8. Reproducibility

- Python 3.10 or later, with NumPy and pandas only.
- Every random result is controlled by the seed. `run_replications` runs one replication per seed, so the same list of seeds always gives the same table.
- `cafe_model.py` has no `input()` and does not open plots when imported. Experiments are under `if __name__ == "__main__":`. Run the example with `python cafe_model.py`.

```python
from cafe_model import BASE_CONFIG, simulate_cafe, run_replications

result = simulate_cafe(BASE_CONFIG, seed=42)           # one replication
table = run_replications(BASE_CONFIG, range(1, 41))    # 40 replications, seeds 1 to 40
```

---

## 9. Comparing plans

One run can be lucky or unlucky, so we run each plan at least 40 times on the **same seeds**. Because the same seed means the same customers, we compare plans seed by seed: the **paired difference** (plan profit minus base profit) removes most of the luck. We then calculate the mean difference and its 95% confidence interval:

> 95% CI = x-bar ± 1.96 × s / √n  (the formula from Labs 4 and 5; for n = 40 the exact t value would be about 2.02)

```python
plans = {
    "2 baristas (base)": BASE_CONFIG,
    "3 baristas": {**BASE_CONFIG, "n_baristas": 3},
    "2 baristas, queue 4": {**BASE_CONFIG, "max_queue": 4},
}
table, raw = compare_plans(plans, seeds=range(1, 41), outcome="profit")
```

(`compare_plans` and `mean_ci` are in `cafe_model.py`.)

**Example (baseline café, 40 seeds, profit per lunch in baht)**

| Plan | Mean profit | 95% CI of mean | Difference vs base | 95% CI of difference |
|---|---:|---|---:|---|
| 2 baristas (base) | 3,665.5 | [3,529.0, 3,802.0] | - | - |
| 3 baristas | 3,656.5 | [3,508.9, 3,804.1] | −9.0 | [−96.3, 78.3] |
| 2 baristas, queue limit 4 | 3,576.5 | [3,434.2, 3,718.8] | −89.0 | [−119.3, −58.7] |

For 3 baristas, the 40 differences have a mean of −9.0 baht and a standard deviation of about 282 baht, so the half-width is 1.96 × 282 / √40 ≈ 87 baht.

**How to read the result.** If the interval of the difference is entirely above 0, the plan is better; entirely below 0, it is worse; if it includes 0, we cannot tell the plans apart and we say so honestly.

- **3 baristas:** the interval includes 0, so we cannot say a third barista changes profit. Its extra staffing cost (120 baht × 2 hours = 240 baht) is not clearly paid back by extra sales.
- **Queue limit 4:** the interval is entirely below 0, so cutting the line to 4 people lowers profit by roughly 59 to 119 baht per lunch.

**What we report to the owner:** one table, one graph, the main difference with its 95% confidence interval, one sentence of advice in baht, minutes and customers, and one limitation that could change the advice (Section 7).
