"""Café Poisson: SCIM211 coffee shop simulation (discrete-event, event list)."""

import numpy as np
import pandas as pd

# Café Poisson on a normal lunch (all numbers come from the project handout).
BASE_CONFIG = {
    "run_minutes": 120.0,
    "arrival_rate_per_hour": 30.0,
    "n_baristas": 2,
    "simple_order_probability": 0.45,
    "mean_service_simple": 2.0,
    "mean_service_complex": 4.0,
    "mean_patience": 10.0,
    "price_simple": 85.0,
    "price_complex": 120.0,
    "cost_simple": 25.0,
    "cost_complex": 40.0,
    "barista_cost_per_hour": 120.0,
    "max_queue": 8,
}

# Event kinds. The number is also the tie-break order: if two events happen at
# exactly the same time, a service ends first, then a patience runs out,
# then a new customer arrives (same rule as Lab 5: departure before arrival).
END_SERVICE = 0
RENEGE = 1
ARRIVAL = 2


def generate_arrivals(config, rng):
    """Arrival times of a Poisson process on [0, run_minutes).

    Gaps are Exponential with mean 60 / rate minutes.
    HACKATHON: to add a lunch rush, change ONLY this function.
    """
    times = []
    rate = float(config["arrival_rate_per_hour"])
    if rate <= 0:
        return times                       # nobody arrives
    mean_gap = 60.0 / rate                 # rng.exponential wants the MEAN, not the rate
    t = rng.exponential(mean_gap)
    while t < config["run_minutes"]:
        times.append(t)
        t += rng.exponential(mean_gap)
    return times


def make_customer(customer_id, arrival, config, rng):
    """Draw everything random about ONE customer when the customer is created.

    Because the random numbers belong to the customer (not to the café), two
    plans run with the same seed see exactly the same customers.
    HACKATHON: add new customer attributes (e.g. a customer type) here.
    """
    is_simple = rng.random() < config["simple_order_probability"]
    mean_service = config["mean_service_simple"] if is_simple else config["mean_service_complex"]
    service_time = rng.exponential(mean_service)

    if config["mean_patience"] is None:
        patience = None                    # this customer never gives up
    else:
        m = float(config["mean_patience"])
        patience = rng.uniform(0.5 * m, 1.5 * m)

    return {
        "id": customer_id,
        "arrival": arrival,
        "is_simple": is_simple,
        "service": service_time,
        "patience": patience,
    }


def choose_next(queue, customers):
    """Return the id of the waiting customer who is served next.

    First come, first served: the customer at the front of the queue.
    HACKATHON: to add a priority rule, change ONLY this function.
    """
    return queue[0]


def start_service(customer, clock, state, events):
    """A free barista starts making this customer's drink."""
    state["free"] -= 1
    state["waits"].append(clock - customer["arrival"])
    state["busy_time"] += customer["service"]      # every accepted customer finishes
    events.append((clock + customer["service"], END_SERVICE, customer["id"]))


def simulate_cafe(config, seed):
    """Run one complete café replication and return a result dictionary."""
    rng = np.random.default_rng(seed)

    run_minutes = float(config["run_minutes"])
    n_baristas = int(config["n_baristas"])
    max_queue = config["max_queue"]

    # 1. Create all customers (arrival time + order + service time + patience).
    arrival_times = generate_arrivals(config, rng)
    customers = [make_customer(i, t, config, rng) for i, t in enumerate(arrival_times)]

    # 2. System state and event list. An event is (time, kind, customer id).
    events = [(c["arrival"], ARRIVAL, c["id"]) for c in customers]
    queue = []                                     # ids of waiting customers, front first
    state = {"free": n_baristas, "busy_time": 0.0, "waits": []}
    n_balked = 0
    n_reneged = 0
    n_served_simple = 0
    n_served_complex = 0
    last_end = 0.0                                 # time of the last service completion

    # 3. Event loop: always take the earliest event.
    while events:
        event = min(events)
        events.remove(event)
        clock, kind, cid = event
        customer = customers[cid]

        if kind == ARRIVAL:
            if state["free"] > 0:                              # a barista is free
                start_service(customer, clock, state, events)
            elif max_queue is not None and len(queue) >= max_queue:
                n_balked += 1                                   # queue full: leave at once
            else:
                queue.append(cid)                               # join the queue
                if customer["patience"] is not None:
                    events.append((clock + customer["patience"], RENEGE, cid))

        elif kind == RENEGE:
            if cid in queue:                                    # still waiting: give up
                queue.remove(cid)
                n_reneged += 1

        else:  # END_SERVICE
            last_end = clock
            state["free"] += 1
            if customer["is_simple"]:
                n_served_simple += 1
            else:
                n_served_complex += 1

            if queue:                                           # next waiting customer
                next_id = choose_next(queue, customers)
                queue.remove(next_id)
                nxt = customers[next_id]
                if nxt["patience"] is not None:                 # cancel their patience event
                    stale = (nxt["arrival"] + nxt["patience"], RENEGE, next_id)
                    if stale in events:
                        events.remove(stale)
                start_service(nxt, clock, state, events)

    # 4. Outputs.
    n_arrivals = len(customers)
    n_served = n_served_simple + n_served_complex
    n_lost = n_balked + n_reneged
    finish_time = max(run_minutes, last_end)
    waits = state["waits"]

    if n_served > 0:
        mean_wait = float(np.mean(waits))
        p90_wait = float(np.percentile(waits, 90))
        max_wait = float(np.max(waits))
    else:
        mean_wait = p90_wait = max_wait = 0.0

    capacity_time = n_baristas * finish_time
    utilisation = state["busy_time"] / capacity_time if capacity_time > 0 else 0.0

    revenue = n_served_simple * config["price_simple"] + n_served_complex * config["price_complex"]
    ingredient_cost = n_served_simple * config["cost_simple"] + n_served_complex * config["cost_complex"]
    staff_cost = n_baristas * config["barista_cost_per_hour"] * run_minutes / 60.0
    total_cost = ingredient_cost + staff_cost

    return {
        "run_minutes": run_minutes,
        "finish_time": float(finish_time),
        "n_arrivals": n_arrivals,
        "n_served": n_served,
        "n_lost": n_lost,
        "n_balked": n_balked,
        "n_reneged": n_reneged,
        "n_served_simple": n_served_simple,
        "n_served_complex": n_served_complex,
        "mean_wait": mean_wait,
        "p90_wait": p90_wait,
        "max_wait": max_wait,
        "throughput_per_hour": n_served / (run_minutes / 60.0),
        "utilisation": float(utilisation),
        "revenue": float(revenue),
        "total_cost": float(total_cost),
        "profit": float(revenue - total_cost),
    }


def run_replications(config, seeds):
    """Run one replication per seed and return a pandas DataFrame."""
    rows = []
    for seed in seeds:
        result = simulate_cafe(config, seed)
        result["seed"] = seed
        rows.append(result)
    df = pd.DataFrame(rows)
    return df[["seed"] + [c for c in df.columns if c != "seed"]]


def mean_ci(values, z=1.96):
    """Mean and 95% confidence interval: mean +/- 1.96 * sd / sqrt(R) (Lab 4/5)."""
    values = np.asarray(values, dtype=float)
    mean = values.mean()
    if len(values) < 2:
        return mean, mean, mean
    half = z * values.std(ddof=1) / np.sqrt(len(values))
    return mean, mean - half, mean + half


def compare_plans(plans, seeds, outcome="profit"):
    """Run every plan on the SAME seeds and compare with the first plan.

    plans   : dict {plan name: config}
    returns : (summary table, dict of the raw replication tables)
    """
    results = {name: run_replications(cfg, seeds) for name, cfg in plans.items()}
    base = results[list(plans)[0]][outcome].to_numpy()

    rows = []
    for name, df in results.items():
        values = df[outcome].to_numpy()
        mean, lo, hi = mean_ci(values)
        d_mean, d_lo, d_hi = mean_ci(values - base)       # paired difference
        rows.append({
            "plan": name,
            "runs": len(values),
            f"mean_{outcome}": mean,
            "ci_low": lo,
            "ci_high": hi,
            "diff_vs_first": d_mean,
            "diff_ci_low": d_lo,
            "diff_ci_high": d_hi,
        })
    return pd.DataFrame(rows).set_index("plan"), results


if __name__ == "__main__":
    seeds = range(1, 41)
    df = run_replications(BASE_CONFIG, seeds)
    print(df[["mean_wait", "p90_wait", "n_served", "n_lost", "utilisation", "profit"]].describe().round(2))
    plans = {
        "2 baristas": BASE_CONFIG,
        "3 baristas": {**BASE_CONFIG, "n_baristas": 3},
    }
    table, _ = compare_plans(plans, seeds)
    print(table.round(2))
