import time
from datetime import datetime
from django.utils import timezone
from .raffle import new_raffle


class Interval:
    def __init__(self, name, start, end, format='%d/%m/%Y'):
        self.name = name
        self.start = time.mktime(time.strptime(start, format))
        self.end = time.mktime(time.strptime(end, format))

    def is_valid(self):
        current = time.time()
        if current > self.end or current < self.start:
            return False
        return True

    def generate_condition(self):
        return {
            self.name: self.is_valid()
        }

    def raffle(self, email):
        if self.is_valid():
            return {'raffle': new_raffle(email)}
        return {}


class AllConditions:
    # TODO: remove this logic
    bonus_newyear = Interval('bonus_newyear', '13/1/2020', '31/1/2020')

    def generate_condition(self):
        return {
            **self.bonus_newyear.generate_condition(),
            # add other conditions
        }

    def raffle(self, email):
        return self.bonus_newyear.raffle(email)


conditions = AllConditions()