import csv

def export_results(market, filepath_prefix="event_results"):
    """
    Writes two CSVs on shutdown:
      - {filepath_prefix}_summary.csv  -- one row per drink, totals
      - {filepath_prefix}_history.csv  -- one row per (drink, tick) price entry
    """
    summary_path = f"{filepath_prefix}_summary.csv"
    history_path = f"{filepath_prefix}_history.csv"

    # --- summary: one row per drink ---
    with open(summary_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["drink", "base_price", "final_price", "total_sold"])
        for name, drink in market.drinks.items():
            writer.writerow([name, drink.base_price, round(drink.price, 2), drink.count])

    # --- history: one row per (drink, tick_index, price) ---
    with open(history_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["drink", "tick", "price"])
        for name, drink in market.drinks.items():
            for tick_index, price in enumerate(drink.history):
                writer.writerow([name, tick_index, round(price, 2)])

    print(f"Saved {summary_path} and {history_path}")