import tkinter as tk


def build_bartender_window(parent, market, on_update=None):
    """
    Builds the bartender input screen inside `parent` (a Tk root or
    Toplevel window). `market` is the shared Market instance.

    `on_update` is an optional callback (typically the display's
    refresh() function) — called once after every committed order,
    so the price board can catch up. Kept optional/decoupled: this
    file doesn't need to know the display exists, it just calls
    on_update() if it was given one.
    """

    frame = tk.Frame(parent)
    frame.pack(fill="both", expand=True, padx=10, pady=10)

    # quantity_vars maps drink name -> IntVar holding the typed-in amount
    # for that drink, not-yet-committed. IntVar works like StringVar but
    # for integers, and Tk Entry/Spinbox widgets can bind directly to it.
    quantity_vars = {}

    for i, name in enumerate(market.drinks):
        # drink name label
        name_label = tk.Label(frame, text=name, font=("Helvetica", 14))
        name_label.grid(row=i, column=0, sticky="w", padx=5, pady=5)

        # quantity input for this drink, defaults to 0
        qty_var = tk.IntVar(value=0)
        qty_entry = tk.Spinbox(
            frame, from_=0, to=99, textvariable=qty_var, width=5,
            font=("Helvetica", 14)
        )
        qty_entry.grid(row=i, column=1, padx=5, pady=5)

        quantity_vars[name] = qty_var

    def commit_order():
        """
        Runs when the bartender clicks "Commit Order". Goes through
        every drink's quantity box, and if it's non-zero, calls
        market.buy(name) that many times (so all the normal bump/
        clamp/history logic in Drink runs exactly as it would for
        individual clicks). Resets all quantity boxes back to 0
        afterward, then tells the display to refresh (once, not
        once per drink) via on_update().
        """
        for name, qty_var in quantity_vars.items():
            qty = qty_var.get()
            for _ in range(qty):
                market.buy(name)
            qty_var.set(0)  # reset the box after committing

        if on_update:
            on_update()

    commit_button = tk.Button(
        frame, text="Commit Order", font=("Helvetica", 14, "bold"),
        command=commit_order
    )
    commit_button.grid(row=len(market.drinks), column=0, columnspan=2, pady=15)

    return commit_order  # exposed mainly for testing without clicking the UI