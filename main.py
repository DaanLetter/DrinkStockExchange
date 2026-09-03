import tkinter as tk

from market import load_menu_from_file
from bartender_ui import build_bartender_window
from display_ui import build_display_window, TICK_INTERVAL_MS, REFRESH_INTERVAL_MS
from export import export_results

MENU_FILE = "menu_tapco.txt"


def main():
    # -------------------------------------------------------------
    # 1. Root window = the bartender's screen. This is the window
    #    that owns the whole app's event loop (mainloop, at the
    #    bottom of this function).
    # -------------------------------------------------------------
    root = tk.Tk()
    root.title("Bartender")
    root.geometry("400x500")

    def on_close():
        export_results(market)
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    # -------------------------------------------------------------
    # 2. Build the market from the menu file. This is the ONE
    #    shared Market instance both windows will read/write.
    # -------------------------------------------------------------
    market = load_menu_from_file(MENU_FILE)

    # -------------------------------------------------------------
    # 3. Display window = a second, separate window (Toplevel).
    #    build_display_window() returns (refresh, displayed_prices):
    #    refresh() catches the board up to current market state;
    #    displayed_prices is the snapshot of what's currently shown,
    #    used by the bartender UI so totals match the board exactly.
    # -------------------------------------------------------------
    display_window = tk.Toplevel(root)
    display_window.title("Price Board")
    display_window.geometry("600x500")

    refresh, displayed_prices = build_display_window(display_window, market)

    # -------------------------------------------------------------
    # 4. Bartender window (built inside root itself). We pass
    #    on_update=refresh so that every committed order calls the
    #    display's refresh() once, right after market.buy() has
    #    run for each unit ordered. We also pass displayed_prices
    #    so the bartender's order total matches whatever the board
    #    is currently showing, not the live/true price underneath.
    # -------------------------------------------------------------
    build_bartender_window(root, market, on_update=refresh, displayed_prices=displayed_prices)

    # -------------------------------------------------------------
    # 5. The two independent timer loops.
    #
    #    tick_loop: runs every TICK_INTERVAL_MS (1 second, per the
    #    config in display_ui.py). Calls market.tick(), which applies
    #    decay/reversion to every drink's price behind the scenes.
    #    Does NOT touch the display at all -- this is the "silent
    #    accumulation" part.
    #
    #    refresh_loop: runs every REFRESH_INTERVAL_MS (1 minute).
    #    Calls refresh(), which is the only thing that actually
    #    updates what's drawn on the board (and the displayed_prices
    #    snapshot the bartender's total relies on).
    #
    #    Both are self-rescheduling via root.after(), same pattern
    #    as the ticker's animate_ticker() from display_ui.py -- each
    #    call schedules the NEXT call before returning, so they run
    #    forever without blocking anything else in the app.
    # -------------------------------------------------------------

    def tick_loop():
        market.tick()
        root.after(TICK_INTERVAL_MS, tick_loop)

    def refresh_loop():
        refresh()
        root.after(REFRESH_INTERVAL_MS, refresh_loop)

    tick_loop()
    refresh_loop()

    # -------------------------------------------------------------
    # 6. Start the event loop. This call blocks here -- everything
    #    from this point on happens via callbacks (button clicks,
    #    the after() timers above) rather than sequential code.
    #    Only one mainloop() is needed even with two windows, since
    #    Toplevel windows share the root's event loop.
    # -------------------------------------------------------------
    root.mainloop()


if __name__ == "__main__":
    main()