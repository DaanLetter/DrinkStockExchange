import random

class Drink:
    def __init__(self, name, base_price):
        self.name =  name
        self.base_price = base_price
        self.price = base_price #current live price, starts off as base price
        self.count = 0 #total number bought
        self.history = [base_price] #for graphing, new prices added later
        self.min_price = base_price*0.5
        self.max_price = base_price*3
        self.demand = 0.0 #decaying measure of recent purcahases, for use in future demand-based pricing

    def register_purchase(self):
        #called when bartender logs a drink
        self.count += 1
        self.demand += 1
        self.apply_bump()
        self.clamp_price()
        self.history.append(self.price)

    def apply_bump(self, bumpsigma = 0.03, demand_scaling =0.04):
       #formula for bumping price with random noise when drink gets bought
       sigma = bumpsigma * self.base_price
       noisebump = random.gauss(self.base_price*0.02, sigma)

       scaledbump = noisebump * (1 + self.demand*demand_scaling) #scale bump by demand, so that more popular drinks get bigger bumps   
       self.price += scaledbump


    def apply_decay(self, reversion_rate = 0.03, sigmafrac = 0.05):
        #decay over time, using mean reversion and gaussian noise, the Ornstein-Uhlenbeck process
        sigma = sigmafrac * self.base_price
        noise = random.gauss(0, sigma)

        self.price += reversion_rate*(self.base_price - self.price) + noise

    def demand_decay(self, decay_rate = 0.300):
        #decay the demand measure over time, so that old purchases don't affect price forever
        self.demand *= (1 - decay_rate)


    def clamp_price(self):
        #keep price between min and max
        self.price = max(self.min_price, min(self.price, self.max_price))

    def maybe_crash(self, crash_sensitivity=0.08, crash_severity=0.4):
        price_ratio = self.price / self.base_price
        crash_prob = max(0, crash_sensitivity * (price_ratio - 1))  # 0 if at/below base
        if random.random() < crash_prob:
            self.price -= self.price * crash_severity  # e.g. halve it
            return True
        return False   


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
            drink.maybe_crash()
            drink.demand_decay()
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