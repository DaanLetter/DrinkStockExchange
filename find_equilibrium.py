import math
import itertools

def expected_drift(price, base_price, demand,
                    base_prob, sensitivity,
                    bump_mean_frac, demand_scaling,
                    reversion_rate):
    price_ratio = price / base_price
    prob = base_prob * math.exp(-sensitivity * (price_ratio - 1))

    expected_bump = (base_price * bump_mean_frac) * (1 + demand * demand_scaling)
    upward = prob * expected_bump

    downward = (1 - prob) * reversion_rate * (price - base_price)

    return upward - downward


def find_equilibrium(base_price, demand, base_prob, sensitivity,
                      bump_mean_frac, demand_scaling, reversion_rate,
                      price_max_multiple=10, step=0.01):
    """
    Scans upward from base_price looking for the first point where
    drift flips from positive to negative -- that's the equilibrium.
    Returns None if no such point is found within the scanned range
    (meaning: this parameter combo doesn't stabilize, at least not
    below price_max_multiple * base_price).
    """
    price = base_price
    prev_drift = expected_drift(price, base_price, demand, base_prob,
                                 sensitivity, bump_mean_frac, demand_scaling,
                                 reversion_rate)

    while price < base_price * price_max_multiple:
        price += step
        drift = expected_drift(price, base_price, demand, base_prob,
                                sensitivity, bump_mean_frac, demand_scaling,
                                reversion_rate)
        if prev_drift > 0 and drift <= 0:
            return price  # found the crossing point
        prev_drift = drift

    return None  # never crossed -- unstable within this range


# =====================================================================
# THE SWEEP -- same "internal" parameters as your grid search before,
# but now checked analytically (instant) rather than via simulation.
# =====================================================================
BASE_PRICE = 2.0
DEMAND_ASSUMED = 2.0     # a plausible "typical" demand level, see caveat below
BASE_PROB = 0.1          # test at the QUIET busyness level, since that's
SENSITIVITY = 5.0        # where your last combo actually failed

reversion_rate_values = [0.01, 0.03, 0.05, 0.08]
bump_mean_frac_values = [0.005, 0.01, 0.02]
demand_scaling_values = [0.05, 0.1, 0.2]

results = []
combos = list(itertools.product(reversion_rate_values, bump_mean_frac_values, demand_scaling_values))

for reversion_rate, bump_mean_frac, demand_scaling in combos:
    eq_price = find_equilibrium(
        BASE_PRICE, DEMAND_ASSUMED, BASE_PROB, SENSITIVITY,
        bump_mean_frac, demand_scaling, reversion_rate
    )
    results.append({
        "reversion_rate": reversion_rate,
        "bump_mean_frac": bump_mean_frac,
        "demand_scaling": demand_scaling,
        "equilibrium_price": eq_price,
    })

# sort so combos with NO equilibrium (None) show up clearly, and
# among the rest, closest-to-base_price first
results.sort(key=lambda r: (r["equilibrium_price"] is None,
                             abs((r["equilibrium_price"] or 0) - BASE_PRICE)))

print(f"{'reversion':>9} {'bump_frac':>9} {'dem_scl':>8} | equilibrium_price")
for r in results:
    eq = f"{r['equilibrium_price']:.2f}" if r["equilibrium_price"] else "NONE (unstable)"
    print(f"{r['reversion_rate']:9.3f} {r['bump_mean_frac']:9.3f} {r['demand_scaling']:8.3f} | {eq}")