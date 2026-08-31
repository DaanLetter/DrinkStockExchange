import random
import matplotlib.pyplot as plt
from market import Drink  # reuses your actual Drink class as-is
import numpy as np

NUM_TICKS = 20000
PURCHASE_PROBABILITY = 0.1  # chance of a "purchase" happening on any given tick

drink = Drink("Beer", base_price=2.0)

history = [drink.price]
purchase_ticks = []  # track when purchases happened, for plotting markers

def purchase_probability(drink, base_prob=0.3, sensitivity=1.0):
    """
    Higher price -> lower chance of a purchase happening this tick.
    sensitivity controls how sharply demand falls off as price rises
    above base_price.
    """
    price_ratio = drink.price / drink.base_price
    prob = base_prob / (1 + sensitivity * (price_ratio - 1))
    return max(0, prob)  # never go negative


for t in range(NUM_TICKS):
    prob = purchase_probability(drink, base_prob=0.1, sensitivity=5.0)
    if random.random() < prob:
        drink.register_purchase()
        purchase_ticks.append(t)
    else:
        drink.apply_decay(reversion_rate=0.01, sigmafrac=0.04)
        drink.clamp_price()
    history.append(drink.price)

print(f"Start price:      {history[0]:.2f}")
print(f"End price:        {history[-1]:.2f}")
print(f"Min price:        {min(history):.2f}")
print(f"Max price:        {max(history):.2f}")
print(f"Avg price:        {sum(history)/len(history):.2f}")
print(f"Total purchases:  {drink.count}")

plt.plot(history, label="Beer price", linewidth=1)
plt.axhline(drink.base_price, color="gray", linestyle="--", label="base_price")

# mark each purchase tick with a small dot, so you can see bumps vs decay visually
plt.scatter(purchase_ticks, [history[t] for t in purchase_ticks],
            color="orange", s=15, zorder=5, label="purchase")
window = 200
rolling_avg = np.convolve(history, np.ones(window)/window, mode='valid')
plt.plot(rolling_avg, color="red", linewidth=2, label=f"{window}-tick rolling avg")
plt.xlabel("Tick")
plt.ylabel("Price (€)")
plt.title(f"Bump + OU decay simulation ({NUM_TICKS} ticks, "
          f"~{PURCHASE_PROBABILITY*100:.0f}% purchase chance/tick)")
plt.legend()
plt.grid(True)
plt.show()