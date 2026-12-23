"""Café Poisson, Group 6 challenge: Rush Before the Afternoon Break.

Changed copy of cafe_model.py. Every change is marked with "CHALLENGE".
Run:  python challenge_model.py
"""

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

# CHALLENGE: closing rush, overtime and the closing rule.
CHALLENGE_CONFIG = {
    **BASE_CONFIG,
    "rush_start": 100.0,                   # rush runs from here until the door closes
    "rush_multiplier": 1.4,                # 30/hour -> 42/hour
    "overtime_cost_per_minute": 25.0,      # THB per minute, for EACH barista
    "closing_rule": "none",                # "none", "all" or "complex"
    "cutoff_minute": 110.0,                # the rule applies at or after this minute
}

# "Classic" in the handout = simple order, "specialty" = complex order.
PLANS = {
    "Plan A": {**CHALLENGE_CONFIG, "closing_rule": "none"},
    "Plan B": {**CHALLENGE_CONFIG, "closing_rule": "all"},
    "Plan C": {**CHALLENGE_CONFIG, "closing_rule": "complex"},
}
SEEDS = range(2601, 2641)                  # 40 days

# Event kinds. The number is also the tie-break order: if two events happen at
# exactly the same time, a service ends first, then a patience runs out,
# then a new customer arrives (same rule as Lab 5: departure before arrival).
END_SERVICE = 0
RENEGE = 1
ARRIVAL = 2


def generate_arrivals(config, rng):
    """Arrival times on [0, run_minutes), with a faster rate after rush_start.

    CHALLENGE: gaps are drawn at the normal rate, then the part of the time
    axis after rush_start is squeezed by the multiplier. Squeezing time by 1.4
    makes the rate exactly 1.4 times higher there. A gap that crosses minute
    100 is handled correctly: only its part after minute 100 is squeezed.
    """
    start = config["rush_start"]
    m = config["rush_multiplier"]

    def to_clock(s):
        return s if s <= start else start + (s - start) / m

    times = []
    rate = float(config["arrival_rate_per_hour"])
    if rate <= 0:
        return times                       # nobody arrives
    mean_gap = 60.0 / rate                 # rng.exponential wants the MEAN, not the rate
    s = rng.exponential(mean_gap)          # time before squeezing
    while to_clock(s) < config["run_minutes"]:
        times.append(to_clock(s))
        s += rng.exponential(mean_gap)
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


def is_turned_away(customer, config):
    """CHALLENGE: does the plan's closing rule refuse this customer?"""
    if customer["arrival"] < config["cutoff_minute"]:
        return False
    if config["closing_rule"] == "all":
        return True
    if config["closing_rule"] == "complex":
        return not customer["is_simple"]
    return False                           # "none": accept everybody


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
    n_turned_away = 0                              # CHALLENGE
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
            if is_turned_away(customer, config):               # CHALLENGE: rule comes first
                n_turned_away += 1
            elif state["free"] > 0:                            # a barista is free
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
    n_lost = n_turned_away + n_balked + n_reneged     # CHALLENGE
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
    # CHALLENGE: both baristas are paid until the last drink is finished.
    overtime_minutes = max(0.0, finish_time - run_minutes)
    overtime_cost = n_baristas * config["overtime_cost_per_minute"] * overtime_minutes
    total_cost = ingredient_cost + staff_cost + overtime_cost

    return {
        "run_minutes": run_minutes,
        "finish_time": float(finish_time),
        "n_arrivals": n_arrivals,
        "n_served": n_served,
        "n_lost": n_lost,
        "n_turned_away": n_turned_away,
        "n_balked": n_balked,
        "n_reneged": n_reneged,
        "n_served_simple": n_served_simple,
        "n_served_complex": n_served_complex,
        "mean_wait": mean_wait,
        "p90_wait": p90_wait,
        "max_wait": max_wait,
        "throughput_per_hour": n_served / (run_minutes / 60.0),
        "utilisation": float(utilisation),
        "overtime_minutes": float(overtime_minutes),
        "overtime_cost": float(overtime_cost),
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


def recommend(table, results):
    """Handout rule: highest mean profit; if the paired CI against another plan
    includes 0 they cannot be told apart, so take the one losing fewer customers."""
    best = table["mean_profit"].idxmax()
    tied = [best]
    for name in results:
        if name != best:
            diff = results[name]["profit"].to_numpy() - results[best]["profit"].to_numpy()
            _, lo, hi = mean_ci(diff)
            if lo <= 0 <= hi:
                tied.append(name)
    choice = min(tied, key=lambda name: results[name]["n_lost"].mean())
    return best, tied, choice


def plot_differences(table, filename):
    """One graph: paired profit difference from Plan A with its 95% CI."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = list(table.index[1:])
    d = table.loc[names]
    err = [d["diff_vs_first"] - d["diff_ci_low"], d["diff_ci_high"] - d["diff_vs_first"]]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.axvline(0, color="#52514e", linewidth=1, linestyle="--")
    ax.errorbar(d["diff_vs_first"], range(len(names)), xerr=err, fmt="o",
                color="#2a78d6", markersize=9, linewidth=2, capsize=5)
    for y, name in enumerate(names):
        ax.annotate(f"{d.loc[name, 'diff_vs_first']:+.0f} THB", (d.loc[name, "diff_vs_first"], y),
                    xytext=(0, 12), textcoords="offset points", ha="center", color="#0b0b0b")
    ax.set_yticks(range(len(names)), [f"{n} \u2212 Plan A" for n in names])
    ax.set_ylim(len(names) - 0.5, -0.6)
    ax.set_xlabel("Difference in mean daily profit (THB), 95% CI; dashed line = same as Plan A")
    ax.set_title("Daily profit compared with Plan A (40 paired days)", loc="left")
    ax.grid(axis="x", color="#e1e0d9", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig(filename, dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    table, results = compare_plans(PLANS, SEEDS)

    columns = ["profit", "overtime_cost", "n_turned_away", "n_balked",
               "n_reneged", "n_lost", "mean_wait"]
    means = pd.DataFrame({name: df[columns].mean() for name, df in results.items()}).T
    print("Means over 40 days")
    print(means.round(2).to_string())

    print("\nPaired difference in daily profit vs Plan A (THB)")
    print(table[["diff_vs_first", "diff_ci_low", "diff_ci_high"]].iloc[1:].round(2).to_string())

    best, tied, choice = recommend(table, results)
    print(f"\nHighest mean profit: {best}")
    print(f"Cannot be told apart from it (including itself): {', '.join(tied)}")
    print(f"Recommendation: {choice}")

    means.join(table[["diff_vs_first", "diff_ci_low", "diff_ci_high"]]).round(2).to_csv("plan_comparison.csv")
    plot_differences(table, "profit_difference.png")
