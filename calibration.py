import random
import math
import itertools
from market import Drink

# =====================================================================
# SIMULATION / "BUSYNESS" SETTINGS — these describe the fake customers,
# not the market mechanics. Play with these freely; they're separate
# from the parameters being swept below.
# =====================================================================
BASE_PRICE = 2.0
NUM_TICKS = 20_000
BASE_PROB = 0.3          # purchase chance per tick when price == base_price
SENSITIVITY = 5.0        # how sharply purchase chance falls as price rises
STEADY_STATE_FRACTION = 0.2  # use the last 20% of ticks to judge "settled" price


def purchase_probability(price, base_price, base_prob=BASE_PROB, sensitivity=SENSITIVITY):
    price_ratio = price / base_price
    return base_prob * math.exp(-sensitivity * (price_ratio - 1))


# =====================================================================
# PARAMETERS BEING SWEPT — the "internal" market mechanics.
# Each gets a small set of edge/candidate values to test.
# Expand these lists later once you've narrowed down a promising region.
# =====================================================================
reversion_rate_values = [0.01, 0.05]
sigmafrac_values = [0.02, 0.06]        # decay noise strength
bumpsigma_values = [0.004, 0.02]       # bump noise strength
demand_scaling_values = [0.1, 0.5]
demand_decay_rate_values = [0.05, 0.3]  # how fast "demand" cools off per tick


def run_simulation(reversion_rate, sigmafrac, bumpsigma, demand_scaling, demand_decay_rate):
    drink = Drink("Beer", base_price=BASE_PRICE)
    history = [drink.price]
    hit_ceiling_count = 0

    for _ in range(NUM_TICKS):
        prob = purchase_probability(drink.price, drink.base_price)

        if random.random() < prob:
            # manual purchase logic (bypassing register_purchase's hardcoded
            # defaults) so we can inject swept bumpsigma/demand_scaling here
            drink.demand += 1
            noisebump = abs(random.gauss(drink.base_price * 0.01, bumpsigma * drink.base_price))
            scaledbump = noisebump * (1 + drink.demand * demand_scaling)
            drink.price += scaledbump
            drink.count += 1
        else:
            drink.apply_decay(reversion_rate=reversion_rate, sigmafrac=sigmafrac)
            drink.demand *= (1 - demand_decay_rate)

        drink.clamp_price()
        if drink.price >= drink.max_price * 0.99:
            hit_ceiling_count += 1
        history.append(drink.price)

    # judge "settled" behavior using only the tail end of the run,
    # so early ramp-up doesn't distort the average
    steady_start = int(NUM_TICKS * (1 - STEADY_STATE_FRACTION))
    steady_slice = history[steady_start:]
    avg_price = sum(steady_slice) / len(steady_slice)
    price_range = max(steady_slice) - min(steady_slice)  # rough volatility measure

    return avg_price, price_range, hit_ceiling_count


# =====================================================================
# RUN THE GRID SEARCH
# =====================================================================
results = []

combos = list(itertools.product(
    reversion_rate_values, sigmafrac_values, bumpsigma_values,
    demand_scaling_values, demand_decay_rate_values
))

print(f"Running {len(combos)} combinations, {NUM_TICKS} ticks each...")

for reversion_rate, sigmafrac, bumpsigma, demand_scaling, demand_decay_rate in combos:
    avg_price, price_range, hit_ceiling_count = run_simulation(
        reversion_rate, sigmafrac, bumpsigma, demand_scaling, demand_decay_rate
    )
    results.append({
        "reversion_rate": reversion_rate,
        "sigmafrac": sigmafrac,
        "bumpsigma": bumpsigma,
        "demand_scaling": demand_scaling,
        "demand_decay_rate": demand_decay_rate,
        "avg_price": avg_price,
        "price_range": price_range,
        "hit_ceiling_pct": 100 * hit_ceiling_count / NUM_TICKS,
        "distance_from_base": abs(avg_price - BASE_PRICE),
    })

# sort by how close the settled average price is to base_price --
# closest = best "self-stabilizing near base" behavior
results.sort(key=lambda r: r["distance_from_base"])

print(f"\n{'reversion':>9} {'sigmafrac':>9} {'bumpsig':>8} {'dem_scl':>8} "
      f"{'dem_decay':>9} | {'avg_price':>9} {'range':>7} {'ceiling%':>8}")
for r in results:
    print(f"{r['reversion_rate']:9.3f} {r['sigmafrac']:9.3f} {r['bumpsigma']:8.3f} "
          f"{r['demand_scaling']:8.3f} {r['demand_decay_rate']:9.3f} | "
          f"{r['avg_price']:9.2f} {r['price_range']:7.2f} {r['hit_ceiling_pct']:8.1f}")