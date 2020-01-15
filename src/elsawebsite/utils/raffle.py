from api.models import Raffle


def new_raffle(email):
    return Raffle.new(email).id