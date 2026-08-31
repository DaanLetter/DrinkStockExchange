import random

class Drink:
    def __init__(self, name, base_price):
        self.name =  name
        self.base_price = base_price
        self.price = base_price #current live price, starts off as base price
        self.count = 0 #total number bought
        self.history = [base_price] #for graphing, new prices added later
        self.min_price = base_price*0.2
        self.max_price = base_price*5

    def register_purchase(self):
        #called when bartender logs a drink
        self.count += 1
        self.apply_bump()
        self.clamp_price()
        self.history.append(self.price)

    def apply_bump(self):
       #formula for bumping price linearly when drink gets bought
        self.price += self.base_price*0.02

    def apply_decay(self, reversion_rate = 0.01, sigmafrac = 0.04):
        #decay over time, using mean reversion and gaussian noise, the Ornstein-Uhlenbeck process
        sigma = sigmafrac * self.base_price
        noise = random.gauss(0, sigma)

        self.price += reversion_rate*(self.base_price - self.price) + noise


    def clamp_price(self):
        #keep price between min and max
        self.price = max(self.min_price, min(self.price, self.max_price))


class Market:
    def __init__(self):
        self.drinks = {} #empty drinks dict which will fill up when different drinks are added

    def add_drink(self, name, base_price):
        self.drinks[name] = Drink(name, base_price)

    def buy(self, name):
        drink = self.drinks[name] #look up the instance
        drink.register_purchase() #make it update itself

    def tick(self):
        #runs every tick

        for drink in self.drinks.values():
            drink.apply_decay() #change to mean reversion later maybe
            drink.clamp_price()
            drink.history.append(drink.price)

def load_menu_from_file(filepath):
    """
    Reads a txt file of 'name,price' lines and returns a Market
    pre-populated with those drinks. Keeps file-format concerns
    separate from Market/Drink themselves.
    """
    market = Market()
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):  # skip blanks/comments
                continue
            name, price_str = line.split(",")
            market.add_drink(name.strip(), float(price_str.strip()))
    return market