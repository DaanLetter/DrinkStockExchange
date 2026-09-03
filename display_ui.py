import tkinter as tk

# =====================================================================
# CONFIG — timing/layout constants live here, separate from logic,
# so you (or someone else) can tune them without touching the rest
# of the file. Nothing below this block should need to change often.
# =====================================================================

SPACING = 350              # pixels of horizontal space allocated per drink on the ticker
SCROLL_STEP_PX = 2         # how many pixels the ticker moves left per animation frame
ANIMATION_INTERVAL_MS = 30 # how often the ticker animation frame updates (30ms ~= 33fps)

# NOTE: these two are about WHEN prices actually change / get displayed,
# not about the ticker scrolling (that's the two constants above, and
# it runs completely independently, all the time, regardless of these).
TICK_INTERVAL_MS = 1_000        # 1 tick = 1 second (decay/reversion step, called from main.py)
REFRESH_INTERVAL_MS = 60_000    # board display refresh = every 1 minute (called from main.py)


def build_display_window(parent, market):
    """
    Builds the price-board display inside `parent` (a Tk root or Toplevel window).
    `market` is the Market instance holding all Drink objects — this function
    only ever READS from market, it never changes prices itself.

    Returns (refresh, displayed_prices):
      - refresh() updates the on-screen prices/percentages to catch up to
        the current market state (call it e.g. once a minute, or right
        after a bartender commit, from main.py).
      - displayed_prices is a dict of name -> whatever price is CURRENTLY
        shown on the board. It's only ever written to inside refresh(),
        so anything reading it (e.g. the bartender's order total) always
        matches what's visually on screen, never a live price that
        hasn't been shown yet. This same dict also drives the ticker's
        percentage-change calculation (change since the LAST refresh,
        not since the drink's original base_price).
    """

    # -----------------------------------------------------------------
    # PART 1: the static price grid (one row per drink: name | price)
    # -----------------------------------------------------------------

    frame = tk.Frame(parent, bg="black")
    frame.pack(fill="both", expand=True)

    # price_labels maps drink name -> (the Label widget showing price,
    # the StringVar controlling that label's text). We keep this dict
    # around so refresh() can find and update the right widgets later
    # without having to rebuild the whole grid every time.
    price_labels = {}

    # displayed_prices is THE single snapshot of "what's on the board
    # right now". Initialized to each drink's starting price. Both the
    # ticker's % change AND the bartender's order total read from this
    # same dict, so there's only one source of truth for "displayed
    # price" instead of two separate snapshots that could drift apart.
    displayed_prices = {name: drink.price for name, drink in market.drinks.items()}

    for i, name in enumerate(market.drinks):
        # left column: the drink's name, static text, never changes
        name_label = tk.Label(
            frame, text=name, font=("Helvetica", 20), fg="white", bg="black"
        )
        name_label.grid(row=i, column=0, sticky="w", padx=20, pady=5)

        # right column: the drink's price. We use a StringVar instead of
        # a plain string so we can update the displayed text later via
        # price_var.set(...) without touching the widget itself.
        price_var = tk.StringVar(value=f"\u20ac{market.drinks[name].price:.2f}")
        price_label = tk.Label(
            frame, textvariable=price_var, font=("Helvetica", 20, "bold"),
            fg="white", bg="black"
        )
        price_label.grid(row=i, column=1, sticky="e", padx=20, pady=5)

        price_labels[name] = (price_label, price_var)

    # -----------------------------------------------------------------
    # PART 2: the scrolling ticker at the bottom (stock-exchange style)
    # -----------------------------------------------------------------

    # A Canvas is a blank drawing surface — unlike Label, it lets us place
    # multiple independently-colored/movable text items and animate them.
    ticker_canvas = tk.Canvas(parent, height=50, bg="black", highlightthickness=0)
    ticker_canvas.pack(fill="x", side="bottom")

    # ticker_items maps (drink_name, rep) -> canvas item id.
    # "rep" (0 or 1) distinguishes the two side-by-side copies of the
    # ticker content — see build_ticker_items() below for why we need two.
    ticker_items = {}

    def build_ticker_items():
        """
        Creates two identical copies of the ticker content, placed
        back-to-back horizontally. This duplication is what makes the
        scroll loop seamless: when copy #1 has scrolled fully off the
        left edge, copy #2 is sitting exactly where copy #1 started,
        so we can snap the whole canvas back by one content-width with
        no visible jump, and the illusion of infinite scrolling holds.
        """
        ticker_canvas.delete("all")   # wipe any previous items first
        ticker_items.clear()

        names = list(market.drinks.keys())
        total_width = SPACING * len(names)  # width of ONE full copy of the ticker

        for rep in range(2):  # rep 0 = first copy, rep 1 = second copy right after it
            for i, name in enumerate(names):
                x = i * SPACING + rep * total_width
                # create_text draws one piece of text at (x, y) and returns
                # an id we can use later to move/recolor/retext it directly,
                # without recreating it (recreating every frame would be slow
                # and would also break the animation's own moved position).
                item_id = ticker_canvas.create_text(
                    x, 25, text="", anchor="w",
                    font=("Helvetica", 16, "bold"), fill="white"
                )
                ticker_items[(name, rep)] = item_id

        return total_width

    total_width = build_ticker_items()

    def update_ticker_text():
        """
        Rewrites the TEXT and COLOR of every ticker item to match the
        current market state. Does NOT move anything — text position is
        entirely controlled by animate_ticker(), completely separately.
        This function only needs to run when prices actually change,
        i.e. from inside refresh().

        Percentage shown is the change since the LAST refresh (i.e.
        vs. displayed_prices, which only updates inside refresh()),
        not since the drink's original base_price.
        """
        for (name, rep), item_id in ticker_items.items():
            drink = market.drinks[name]
            previous = displayed_prices[name]

            change = drink.price - previous
            pct = (change / previous) * 100 if previous else 0

            color = "green" if pct > 0 else "red" if pct < 0 else "white"
            arrow = "\u25b2" if pct > 0 else "\u25bc" if pct < 0 else "\u2015"  # ▲ ▼ ―

            ticker_canvas.itemconfig(
                item_id,
                text=f"{name}: \u20ac{drink.price:.2f} {arrow} {pct:+.1f}%",
                fill=color
            )

    def animate_ticker():
        """
        Moves every item on the ticker canvas SCROLL_STEP_PX pixels to the
        left, every ANIMATION_INTERVAL_MS milliseconds. This is its own
        independent loop — it keeps running forever via root.after()
        rescheduling itself, regardless of whether refresh() has been
        called or whether prices have changed at all. That's what makes
        the scrolling continuous even between board refreshes.
        """
        ticker_canvas.move("all", -SCROLL_STEP_PX, 0)  # "all" = every item on the canvas

        # check how far the very first item (drink 0, copy 0) has scrolled.
        # coords() returns that item's current (x, y) position.
        first_item_id = ticker_items[(list(market.drinks.keys())[0], 0)]
        x0, _y0 = ticker_canvas.coords(first_item_id)

        if x0 <= -total_width:
            # copy 0 has fully scrolled off the left edge — snap everything
            # back right by exactly one content-width. Because copy 1 is
            # identical and was sitting right where copy 0 started, this
            # jump is invisible to the eye.
            ticker_canvas.move("all", total_width, 0)

        # reschedule itself — this is what makes it a continuous animation
        # loop rather than a one-off move. Runs independently of refresh().
        parent.after(ANIMATION_INTERVAL_MS, animate_ticker)

    animate_ticker()  # kick off the scrolling loop immediately, runs forever from here

    # -----------------------------------------------------------------
    # PART 3: refresh() — the ONLY function that should be called from
    # outside this file. Updates what's DISPLAYED (grid + ticker text/
    # color) to match current market state. Does not touch scrolling.
    # -----------------------------------------------------------------

    def refresh():
        for name, drink in market.drinks.items():
            price_label, price_var = price_labels[name]

            # color reflects change since the LAST refresh (displayed_prices
            # still holds the pre-update snapshot at this point in the loop)
            change = drink.price - displayed_prices[name]
            color = "green" if change > 0 else "red" if change < 0 else "white"

            price_var.set(f"\u20ac{drink.price:.2f}")
            price_label.config(fg=color)

        # update_ticker_text() also needs the OLD displayed_prices values
        # to compute % change, so call it BEFORE overwriting the snapshot
        update_ticker_text()

        # now that both the grid and ticker have used the old snapshot,
        # overwrite it with current prices -- this becomes "last refresh"
        # for next time, and is also what the bartender's total reads.
        for name, drink in market.drinks.items():
            displayed_prices[name] = drink.price

    refresh()  # populate everything correctly the first time, before any external call
    return refresh, displayed_prices