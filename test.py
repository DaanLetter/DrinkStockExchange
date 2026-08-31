import random
import matplotlib.pyplot as plt
from market import Drink  # reuses your actual Drink class, including apply_decay

NUM_TICKS = 2000

drink = Drink("Beer", base_price=2.0)

history = [drink.price]

for _ in range(NUM_TICKS):
    drink.apply_decay(reversion_rate=0.02, sigmafrac=0.075)

    drink.clamp_price()
    history.append(drink.price)

print(f"Start price: {history[0]:.2f}")
print(f"End price:   {history[-1]:.2f}")
print(f"Min price:   {min(history):.2f}")
print(f"Max price:   {max(history):.2f}")
print(f"Avg price:   {sum(history)/len(history):.2f}")

plt.plot(history, label="Beer price")
plt.axhline(drink.base_price, color="gray", linestyle="--", label="base_price")
plt.xlabel("Tick")
plt.ylabel("Price (€)")
plt.title(f"Ornstein-Uhlenbeck decay simulation ({NUM_TICKS} ticks, no purchases)")
plt.legend()
plt.grid(True)
plt.show()