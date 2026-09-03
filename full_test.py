import random
import math
import numpy as np
import matplotlib.pyplot as plt
from market import Drink

# =====================================================================
# TWEAK EVERYTHING HERE
# =====================================================================

# --- simulation / "busyness" settings (fake customer behavior) ---
BASE_PRICE = 2.0
NUM_TICKS = 10_800          # ~3 hours at 1 tick/second, matches the real event length
BASE_PROB = 0.1             # purchase chance per tick when price == base_price
SENSITIVITY = 5.0           # how sharply purchase chance falls as price rises

# --- internal market mechanics (the ones you're actually tuning) ---
REVERSION_RATE = 0.03       # decay: how strongly price gets pulled back to base_price
SIGMAFRAC = 0.05            # decay: noise strength, as a fraction of base_price
BUMP_MEAN_FRAC = 0.005       # bump: average bump size, as a fraction of base_price
                            # (this is hardcoded in market.py's apply_bump -- tweak it

                            # here freely, this script bypasses that hardcoded value)
BUMPSIGMA = 0.03           # bump: noise strength, as a fraction of base_price
DEMAND_SCALING = 0.04        # how much recent demand amplifies bump size
DEMAND_DECAY_RATE = 0.3     # how fast demand cools off per tick with no purchase

ROLLING_WINDOW = 200         # ticks, for the smoothed trend line on the plot
STEADY_STATE_FRACTION = 0.2  # use the last 20% of ticks to report a "settled" average


# =====================================================================
# SIMULATION LOGIC -- shouldn't need to touch below this line
# =====================================================================

def purchase_probability(price, base_price, base_prob, sensitivity):
    price_ratio = price / base_price
    return base_prob * math.exp(-sensitivity * (price_ratio - 1))


def run_simulation():
    drink = Drink("Beer", base_price=BASE_PRICE)
    history = [drink.price]
    purchase_ticks = []

    for t in range(NUM_TICKS):
        prob = purchase_probability(drink.price, drink.base_price, BASE_PROB, SENSITIVITY)

        if random.random() < prob:
            # manual purchase logic, bypassing register_purchase()'s hardcoded
            # apply_bump() defaults, so BUMP_MEAN_FRAC above can actually be tweaked
            drink.demand += 1
            sigma = BUMPSIGMA * drink.base_price
            noisebump = abs(random.gauss(drink.base_price * BUMP_MEAN_FRAC, sigma))
            scaledbump = noisebump * (1 + drink.demand * DEMAND_SCALING)
            drink.price += scaledbump
            drink.count += 1
            purchase_ticks.append(t)
        else:
            drink.apply_decay(reversion_rate=REVERSION_RATE, sigmafrac=SIGMAFRAC)
            drink.demand *= (1 - DEMAND_DECAY_RATE)

        drink.clamp_price()
        history.append(drink.price)

    return drink, history, purchase_ticks


drink, history, purchase_ticks = run_simulation()

# --- stats ---
steady_start = int(NUM_TICKS * (1 - STEADY_STATE_FRACTION))
steady_slice = history[steady_start:]
avg_price = sum(steady_slice) / len(steady_slice)
price_range = max(steady_slice) - min(steady_slice)
hit_ceiling_pct = 100 * sum(1 for p in history if p >= drink.max_price * 0.99) / len(history)

print(f"Ticks simulated:          {NUM_TICKS}")
print(f"Total purchases:          {drink.count}")
print(f"Settled avg price (last {STEADY_STATE_FRACTION*100:.0f}%): {avg_price:.2f}")
print(f"Settled price range:      {price_range:.2f}")
print(f"Time spent at ceiling:    {hit_ceiling_pct:.1f}%")

# --- plot ---
rolling_avg = np.convolve(history, np.ones(ROLLING_WINDOW)/ROLLING_WINDOW, mode='valid')

plt.plot(history, label="Beer price", linewidth=1)
plt.plot(range(ROLLING_WINDOW - 1, len(history)), rolling_avg,
          color="red", linewidth=2, label=f"{ROLLING_WINDOW}-tick rolling avg")
plt.axhline(drink.base_price, color="gray", linestyle="--", label="base_price")
plt.scatter(purchase_ticks, [history[t] for t in purchase_ticks],
            color="orange", s=5, zorder=5, label="purchase")

plt.xlabel("Tick")
plt.ylabel("Price (€)")
plt.title(f"{NUM_TICKS} ticks | base_prob={BASE_PROB} | reversion={REVERSION_RATE} | "
          f"bump_frac={BUMP_MEAN_FRAC} | demand_scl={DEMAND_SCALING}")
plt.legend()
plt.grid(True)
plt.show()