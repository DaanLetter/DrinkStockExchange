import random
import time
import matplotlib.pyplot as plt
from market import load_menu_from_file

# =====================================================================
# CONFIG
# =====================================================================
MENU_FILE = "menu_tapco.txt"          # rename/point this at menu_tapco.txt as needed
NUM_TICKS = 10_800              # ~3 hours at 1 tick/second, matches the real event

ORDER_CHANCE_PER_TICK = 0.15    # chance a bartender "commit" happens on any given tick
MIN_DRINKS_PER_ORDER = 1
MAX_DRINKS_PER_ORDER = 6        # e.g. a round covering several different drinks at once
MIN_QTY_PER_DRINK = 1
MAX_QTY_PER_DRINK = 8           # a genuinely large order for one drink within that round


def simulate():
    market = load_menu_from_file(MENU_FILE)
    drink_names = list(market.drinks.keys())

    total_orders = 0
    total_units_bought = 0
    errors = []

    start_time = time.perf_counter()

    for t in range(NUM_TICKS):
        # decay always runs every tick, same as the real tick_loop in main.py
        try:
            market.tick()
        except Exception as e:
            errors.append((t, "tick", str(e)))
            break

        # occasionally simulate a bartender committing an order covering
        # several different drinks, each with a random (sometimes large) quantity
        if random.random() < ORDER_CHANCE_PER_TICK:
            num_drinks_this_order = random.randint(MIN_DRINKS_PER_ORDER, MAX_DRINKS_PER_ORDER)
            chosen = random.sample(drink_names, min(num_drinks_this_order, len(drink_names)))

            for name in chosen:
                qty = random.randint(MIN_QTY_PER_DRINK, MAX_QTY_PER_DRINK)
                try:
                    for _ in range(qty):
                        market.buy(name)
                    total_units_bought += qty
                except Exception as e:
                    errors.append((t, f"buy({name})", str(e)))

            total_orders += 1

    elapsed = time.perf_counter() - start_time

    return market, drink_names, total_orders, total_units_bought, errors, elapsed


market, drink_names, total_orders, total_units_bought, errors, elapsed = simulate()

# =====================================================================
# EXPLICIT EDGE CASE: one enormous single-drink order, on top of the
# random simulation above -- checks clamping holds under a worst case
# =====================================================================
edge_case_drink = drink_names[5]
before = market.drinks[edge_case_drink].price
try:
    for _ in range(99):  # matches the Spinbox's real max quantity
        market.buy(edge_case_drink)
    edge_case_ok = True
except Exception as e:
    errors.append(("edge_case", f"buy({edge_case_drink}) x99", str(e)))
    edge_case_ok = False
after = market.drinks[edge_case_drink].price

# =====================================================================
# RESULTS
# =====================================================================
print(f"Menu size:              {len(drink_names)} drinks")
print(f"Ticks simulated:        {NUM_TICKS}")
print(f"Simulated orders:       {total_orders}")
print(f"Total units bought:     {total_units_bought}")
print(f"Simulation time:        {elapsed:.2f}s")
print(f"Errors encountered:     {len(errors)}")
for err in errors:
    print(f"  -> {err}")

print(f"\nEdge case: 99x '{edge_case_drink}' in one go")
print(f"  before: {before:.2f}  after: {after:.2f}  "
      f"max_price: {market.drinks[edge_case_drink].max_price:.2f}  "
      f"clamp holding: {after <= market.drinks[edge_case_drink].max_price + 0.001}")

print(f"\n{'name':<25} {'base':>6} {'final':>7} {'min':>7} {'max':>7} {'count':>6}")
for name in drink_names:
    d = market.drinks[name]
    print(f"{name:<25} {d.base_price:6.2f} {d.price:7.2f} "
          f"{min(d.history):7.2f} {max(d.history):7.2f} {d.count:6d}")

# =====================================================================
# PLOT: % change from base_price at end, per drink -- one bar per drink
# =====================================================================
pct_changes = [
    100 * (market.drinks[name].price - market.drinks[name].base_price) / market.drinks[name].base_price
    for name in drink_names
]
colors = ["green" if p >= 0 else "red" for p in pct_changes]

plt.figure(figsize=(12, 6))
plt.bar(drink_names, pct_changes, color=colors)
plt.axhline(0, color="black", linewidth=0.8)
plt.xticks(rotation=75, ha="right")
plt.ylabel("% change from base_price")
plt.title(f"Final price change per drink after {NUM_TICKS} ticks, {total_orders} simulated orders")
plt.tight_layout()
plt.grid(True, axis="y")
plt.show()
