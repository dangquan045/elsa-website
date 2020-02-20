from discount.models import DiscountCode
import copy

PACKAGES = ("lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit", "one_month_credit")

ORDER_DESCRIPTION = {
    'vi': {
        "lifetime_membership": 'Khóa học nói tiếng Anh ELSA không giới hạn',
        "one_year_credit": 'Khóa học nói tiếng Anh ELSA 1 năm',
        "six_months_credit": 'Khóa học nói tiếng Anh ELSA 6 tháng',
        "three_months_credit": 'Khóa học nói tiếng Anh ELSA 3 tháng',
        "one_month_credit": 'Khóa học nói tiếng Anh ELSA 1 tháng',
    },
    'en': {_: _.replace('_', ' ') for _ in PACKAGES}
}
DEFAULT_DISCOUNT_PLAN = {
    'vnd': 'TELVI',
    'usd': 'GLOBAL',
    'thb': 'BDSEACTH'
}

ALL_DISCOUNT_PLAN = {
    'BDSEACTH': {
        'lang': 'vi',
        'currency': 'vnd',
        'base_prices': {
            "lifetime_membership": 14865,
            "one_year_credit": 1599,
            "six_months_credit": 1599,
            "three_months_credit": 519,
            "one_month_credit": 199,
        },
        'discount_percent': {
            "lifetime_membership": "79",
            "one_year_credit": "50",
            "six_months_credit": "0",
            "three_months_credit": "10",
            "one_month_credit": "10",
        },
        'discount_prices': {
            "lifetime_membership": 2973,
            "one_year_credit": 799,
            "six_months_credit": 799,
            "three_months_credit": 439,
            "one_month_credit": 169,
        },
    },
    'BDUNYTH': {
        'lang': 'vi',
        'currency': 'vnd',
        'base_prices': {
            "lifetime_membership": 14865,
            "one_year_credit": 1599,
            "six_months_credit": 1599,
            "three_months_credit": 519,
            "one_month_credit": 199,
        },
        'discount_percent': {
            "lifetime_membership": "79",
            "one_year_credit": "50",
            "six_months_credit": "0",
            "three_months_credit": "25",
            "one_month_credit": "25",
        },
        'discount_prices': {
            "lifetime_membership": 2973,
            "one_year_credit": 799,
            "six_months_credit": 799,
            "three_months_credit": 389,
            "one_month_credit": 149,
        },
    },
    'TELVI': {
        'lang': 'vi',
        'currency': 'vnd',
        'base_prices': {
            "lifetime_membership": 9125000,
            "one_year_credit": 989000,
            "six_months_credit": 489000,
            "three_months_credit": 289000,
            "one_month_credit": 99000,
        },
        'discount_percent': {
            "lifetime_membership": "79",
            "one_year_credit": "10",
            "six_months_credit": "0",
            "three_months_credit": "0",
            "one_month_credit": "0",
        },
        'discount_prices': {
            "lifetime_membership": 1995000,
            "one_year_credit": 895000,
            "six_months_credit": 489000,
            "three_months_credit": 289000,
            "one_month_credit": 99000,
        },
    },
    'GLOBAL': {
        'lang': 'en',
        'currency': 'usd',
        'base_prices': {
            "lifetime_membership": 494.99,
            "one_year_credit": 74.99,
            "six_months_credit": 33.99,  # need to update
            "three_months_credit": 13.99,
            "one_month_credit": 4.99,
        },
        'discount_percent': {
            "lifetime_membership": "79",
            "one_year_credit": "25",
            "six_months_credit": "0",
            "three_months_credit": "0",
            "one_month_credit": "0",
        },
        'discount_prices': {
            "lifetime_membership": 98.99,
            "one_year_credit": 59.99,
            "six_months_credit": 33.99,
            "three_months_credit": 13.99,
            "one_month_credit": 4.99,
        },
    },
    'INFEN': {
        'lang': 'en',
        'currency': 'usd',
        'base_prices': {
            "lifetime_membership": 494.99,
            "one_year_credit": 74.99,
            "six_months_credit": 33.99,
            "three_months_credit": 13.99,
            "one_month_credit": 4.99,
        },
        'discount_percent': {
            "lifetime_membership": "79",
            "one_year_credit": "40",
            "six_months_credit": "0",
            "three_months_credit": "0",
            "one_month_credit": "0",
        },
        'discount_prices': {
            "lifetime_membership": 98.99,
            "one_year_credit": 44.99,
            "six_months_credit": 33.99,
            "three_months_credit": 13.99,
            "one_month_credit": 4.99,
        },
    },
}


def register_new_plan(code, parent_plan, discount_prices=None, discount_percent=None):
    global ALL_DISCOUNT_PLAN
    ALL_DISCOUNT_PLAN[code] = copy.deepcopy(ALL_DISCOUNT_PLAN[parent_plan])
    if discount_prices:
        ALL_DISCOUNT_PLAN[code].update({
            'discount_prices': discount_prices,
        })
    if discount_percent:
        ALL_DISCOUNT_PLAN[code].update({
            'discount_percent': discount_percent,
        })
    return ALL_DISCOUNT_PLAN


register_new_plan('INFVN', 'TELVI')


class DiscountFirst:
    def __init__(self, discount_code, currency):
        if discount_code not in ALL_DISCOUNT_PLAN:
            if currency not in DEFAULT_DISCOUNT_PLAN:
                currency = 'vnd'
            discount_code = DEFAULT_DISCOUNT_PLAN[currency]
        self.plan = ALL_DISCOUNT_PLAN[discount_code]

    def get(self, membership):
        lang = self.plan['lang']
        return {
            'order_description': ORDER_DESCRIPTION.get(lang, ORDER_DESCRIPTION['en'])[membership],
            'base_price': self.plan['base_prices'].get(membership, 0),
            'discount_percent': self.plan['discount_percent'].get(membership, '0'),
            'discount_price': self.plan['discount_prices'].get(membership, 0),
        }

    def check_price(self, price, membership):
        amount_order = self.get(membership)['discount_price']
        if not price:
            price = amount_order
        if float(amount_order) > float(price):
            return False
        return True


class DiscountSecond:
    def __init__(self, price_reducing_second_code):
        self.code = DiscountCode.get(code=price_reducing_second_code)

    def price(self, discount_code, currency, membership):
        price = DiscountFirst(discount_code, currency).get(membership)['discount_price']
        return round(self.code.apply_discount(float(price), membership)[membership])

    def check_price(self, amt, discount_code, currency, membership):
        new_price = self.price(discount_code, currency, membership)
        if new_price > round(float(amt)):
            return False
        return amt


if __name__ == "__main__":
    discount_first = DiscountFirst('INFVN', 'vnd')
    print(discount_first.get('one_year_credit')['discount_price'])
    print(discount_first.check_price(894000, 'one_year_credit'))
    print(register_new_plan('TEST', 'TELVI', {}, {}))

