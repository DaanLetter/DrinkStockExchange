import tkinter as tk

from market import load_menu_from_file
from bartender_ui import build_bartender_window
from display_ui import build_display_window, TICK_INTERVAL_MS, REFRESH_INTERVAL_MS

MENU_FILE = "menu.txt"


def main():
    # -------------------------------------------------------------
    # 1. Root window = the bartender's screen. This is the window
    #    that owns the whole app's event loop (mainloop, at the
    #    bottom of this function).
    # -------------------------------------------------------------
    root = tk.Tk()
    root.title("Bartender")
    root.geometry("400x500")

    # -------------------------------------------------------------
    # 2. Build the market from the menu file. This is the ONE
    #    shared Market instance both windows will read/write.
    # -------------------------------------------------------------
    market = load_menu_from_file(MENU_FILE)

    # -------------------------------------------------------------
    # 3. Display window = a second, separate window (Toplevel).
    #    build_display_window() returns refresh(), a function we
    #    can call any time we want the board to catch up visually
    #    to the current market state.
    # -------------------------------------------------------------
    display_window = tk.Toplevel(root)
    display_window.title("Price Board")
    display_window.geometry("600x500")

    refresh = build_display_window(display_window, market)

    # -------------------------------------------------------------
    # 4. Bartender window (built inside root itself). We pass
    #    on_update=refresh so that every committed order calls the
    #    display's refresh() once, right after market.buy() has
    #    run for each unit ordered.
    # -------------------------------------------------------------
    build_bartender_window(root, market, on_update=refresh)

    # -------------------------------------------------------------
    # 5. The two independent timer loops.
    #
    #    tick_loop: runs every TICK_INTERVAL_MS (1 second, per the
    #    config in display_ui.py). Calls market.tick(), which applies
    #    decay/reversion to every drink's price behind the scenes.
    #
    #    refresh_loop: runs every REFRESH_INTERVAL_MS (1 minute).
    #    Calls refresh(), which is the only thing that actually
    #    updates what's drawn on the board. This is deliberately a
    #    SEPARATE loop from tick_loop, on its own timer, so the
    #    board only visually jumps once a minute even though prices
    #    are quietly changing under the hood every second.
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