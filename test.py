import tkinter as tk
from market import Market
from display_ui import build_display_window
import random

root = tk.Tk()
root.geometry("500x400")
m = Market()
m.add_drink("Beer", 2.0)
m.add_drink("Wine", 4.5)

refresh = build_display_window(root, m)

def simulate():
    m.buy(random.choice(["Beer", "Wine"]))
    refresh()
    root.after(1000, simulate)  # every 1 second, simulate a buy

simulate()
root.mainloop()