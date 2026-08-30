import tkinter as tk


def build_bartender_window(parent, market, on_update=None, displayed_prices=None):
    """
    Builds the bartender input screen inside `parent` (a Tk root or
    Toplevel window). `market` is the shared Market instance.

    `on_update` is an optional callback (typically the display's
    refresh() function) — called once after every committed order,
    so the price board can catch up. Kept optional/decoupled: this
    file doesn't need to know the display exists, it just calls
    on_update() if it was given one.

    `displayed_prices` is the snapshot dict from display_ui.py's
    build_display_window() — name -> whatever price is CURRENTLY
    shown on the board, only updated when refresh() runs. The order
    total is calculated from this, not from market.drinks directly,
    so the bartender always charges exactly what the customer can
    see on the board, never a live price that hasn't been shown yet.
    If not provided (e.g. testing this file standalone without a
    display), falls back to live market prices instead.
    """

    frame = tk.Frame(parent)
    frame.pack(fill="both", expand=True, padx=10, pady=10)

    # quantity_vars maps drink name -> IntVar holding the typed-in amount
    # for that drink, not-yet-committed. IntVar works like StringVar but
    # for integers, and Tk Entry/Spinbox widgets can bind directly to it.
    quantity_vars = {}

    def update_total(*_args):
        """
        Recalculates the running order total from whatever is currently
        typed into the quantity boxes (nothing committed yet). Uses each
        drink's DISPLAYED price (what's on the board right now), not the
        live market price, so the total always matches what the customer
        can actually see.

        *_args absorbs the extra arguments Tkinter's trace passes in
        (variable name, index, mode) -- we don't need any of them, we
        just want this function to re-run whenever a quantity changes.
        """
        total = 0.0
        for name, qty_var in quantity_vars.items():
            # qty_var.get() can briefly fail while a Spinbox is mid-edit
            # (e.g. field temporarily empty) -- guard against that so
            # typing doesn't throw an error mid-keystroke.
            try:
                qty = qty_var.get()
            except tk.TclError:
                qty = 0

            if displayed_prices is not None:
                price = round(displayed_prices[name], 2)
            else:
                price = round(market.drinks[name].price, 2)  # fallback if no display wired up

            total += qty * price
        total_var.set(f"Total: \u20ac{total:.2f}")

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

        # trace_add("write", ...) calls update_total every time this
        # specific qty_var changes (typed, arrow-clicked, or reset via
        # .set()) -- this is what makes the total update live, without
        # needing a separate "recalculate" button.
        qty_var.trace_add("write", update_total)

        quantity_vars[name] = qty_var

    # running total label, placed above the commit button
    total_var = tk.StringVar(value="Total: \u20ac0.00")
    total_label = tk.Label(
        frame, textvariable=total_var, font=("Helvetica", 16, "bold")
    )
    total_label.grid(row=len(market.drinks), column=0, columnspan=2, pady=(10, 0))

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
            qty_var.set(0)  # reset the box after committing -- this also
            # triggers update_total() via the trace, so the total resets
            # to €0.00 on its own, no extra call needed here.

        if on_update:
            on_update()

    commit_button = tk.Button(
        frame, text="Commit Order", font=("Helvetica", 14, "bold"),
        command=commit_order
    )
    commit_button.grid(row=len(market.drinks) + 1, column=0, columnspan=2, pady=15)

    return commit_order  # exposed mainly for testing without clicking the UI