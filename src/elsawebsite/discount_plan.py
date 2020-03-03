#from discount.models import DiscountCode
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
    'en': {_: _.replace('_', ' ').capitalize()  for _ in PACKAGES}
}

ORDER_DESCRIPTION_SHORT = {
    'vi': {
        "lifetime_membership": 'Gói trọn đời',
        "one_year_credit": 'Gói một năm',
        "six_months_credit": 'Gói 6 tháng',
        "three_months_credit": 'Gói 3 tháng',
        "one_month_credit": 'Gói 1 tháng',
    },
    'en': {_: _.replace('_', ' ').capitalize()  for _ in PACKAGES}
}

def create_info(packages_info):
    return {_: packages_info[i] for i, _ in enumerate(PACKAGES)}


class Plans:
    DEFAULT_DISCOUNT_PLAN = {
        'vnd': 'TELVI',
        'usd': 'GLOBAL',
        'thb': 'BDSEACTH',
        'jpy': 'BASEJA',
        'Rp': 'BASEID'
    }

    ALL_DISCOUNT_PLAN = {
        'TELVI': {
            'lang': 'vi',
            'currency': 'vnd',
            'base_prices': create_info([9125000, 989000, 489000, 289000, 99000]),
            'discount_percent': create_info([79, 10, 0, 0, 0]),
            'discount_prices': create_info([1995000, 895000, 489000, 289000, 99000]),
        },
        'BDSEACTH': {
            'lang': 'th',
            'currency': 'thb',
            'base_prices': create_info([14865, 1599, 1599, 519, 199]),
            'discount_percent': create_info([79, 50, 0, 10, 10]),
            'discount_prices': create_info([2973, 799, 1599, 439, 169]),
        },
        'BASEJA': {
            'lang': 'ja',
            'currency': 'jpy',
            'base_prices': create_info([54900, 8089, 3666, 1509, 538]),
            'discount_percent': create_info([79, 25, 0, 0, 0]),
            'discount_prices': create_info([10980, 8089, 5900, 1950, 0]),
        },
        'BASEID': {
            'lang': 'id',
            'currency': 'Rp',
            'base_prices': create_info([54900, 8089, 3666, 1509, 538]),
            'discount_percent': create_info([79, 25, 0, 0, 0]),
            'discount_prices': create_info([1171967, 293639, 5900, 88,774, 0]),
        },
        'GLOBAL': {
            'lang': 'en',
            'currency': 'usd',
            'base_prices': create_info([494.99, 74.99, 33.99, 13.99, 4.99]),
            'discount_percent': create_info([79, 25, 0, 0, 0]),
            'discount_prices': create_info([98.99, 59.99, 33.99, 13.99, 4.99]),
        },
    }

    def __init__(self):
        self.register_new_plan('INFVN', 'TELVI')
        self.register_new_plan('INFID', 'BASEID')
        self.register_new_plan('APPVI', 'TELVI')
        self.register_new_plan('INFJA', 'BASEJA')
        self.register_new_plan('BD', 'TELVI')
        self.register_new_plan('INFEN', 'GLOBAL',
                               discount_percent=create_info([79, 40, 0, 0, 0]),
                               discount_prices=create_info([98.99, 44.99, 33.99, 13.99, 4.99])
                               )
        self.register_new_plan('BDUNYTH', 'BDSEACTH',
                               discount_percent=create_info([79, 50, 0, 25, 25]),
                               discount_prices=create_info([2973, 799, 1599, 389, 149]),
                               )
        self.register_new_plan('VNGOOGLE', 'TELVI',
                               discount_percent=create_info([79, 20, 10, 0, 0]),
                               discount_prices=create_info([1995000, 795000, 439000, 289000, 99000])
                               )

        self.register_new_plan('NEWYEAREVE', 'TELVI',
                               discount_percent=create_info([79, 20, 10, 0, 0]),
                               discount_prices=create_info([1995000, 627000, 439000, 289000, 99000])
                               )
        self.register_new_plan('EVENT', 'TELVI',
                               discount_percent=create_info([79, 20, 10, 0, 0]),
                               discount_prices=create_info([1825000, 689000, 439000, 289000, 99000])
                               )
        self.register_new_plan('VNFRIDAY', 'TELVI',
                               discount_percent=create_info([79, 20, 10, 0, 0]),
                               discount_prices=create_info([1995000, 567000, 439000, 289000, 99000])
                               )

    def register_new_plan(self, code, parent_plan, discount_prices=None, discount_percent=None):
        self.ALL_DISCOUNT_PLAN[code] = copy.deepcopy(self.ALL_DISCOUNT_PLAN[parent_plan])
        if discount_prices:
            self.ALL_DISCOUNT_PLAN[code].update({
                'discount_prices': discount_prices,
            })
        if discount_percent:
            self.ALL_DISCOUNT_PLAN[code].update({
                'discount_percent': discount_percent,
            })
        return self.ALL_DISCOUNT_PLAN


plans = Plans()


class DiscountFirst:
    """
    The real price offer to user
    """
    def __init__(self, discount_code, currency):
        if discount_code not in plans.ALL_DISCOUNT_PLAN:
            if currency not in plans.DEFAULT_DISCOUNT_PLAN:
                currency = 'vnd'
            discount_code = plans.DEFAULT_DISCOUNT_PLAN[currency]

        self.plan = plans.ALL_DISCOUNT_PLAN[discount_code]

    def get(self, membership):
        lang = self.plan['lang']
        return {
            'order_description': ORDER_DESCRIPTION.get(lang, ORDER_DESCRIPTION['en'])[membership],
            'base_price': self.plan['base_prices'].get(membership, 0),
            'discount_percent': self.plan['discount_percent'].get(membership, '0'),
            'discount_price': self.plan['discount_prices'].get(membership, 0),
            'order_description_short': ORDER_DESCRIPTION_SHORT.get(lang, ORDER_DESCRIPTION_SHORT['en'])[membership],
        }

    def check_price(self, price, membership):
        amount_order = self.get(membership)['discount_price']
        if not price:
            price = amount_order
        if float(amount_order) > float(price):
            return False
        return True

    def re_calulate_discount(self, amt, membership):
        base_price = self.get(membership)['base_price']
        print(base_price)
        return 100 - round(100 * float(amt)/float(base_price))


class DiscountSecond:
    """
    Discount code that apply on real price offer to user
    """
    def __init__(self, price_reducing_second_code):
        self.code = DiscountCode.get(code=price_reducing_second_code)

    def price(self, discount_code, currency, membership):
        price = DiscountFirst(discount_code, currency).get(membership)['discount_price']
        if '.' in str(price):
            decimal_len = len(str(price).rsplit('.', 1)[-1])
            return round(self.code.apply_discount(float(price), membership)[membership], decimal_len)
        return round(self.code.apply_discount(float(price), membership)[membership])

    def check_price(self, amt, discount_code, currency, membership):
        new_price = self.price(discount_code, currency, membership)
        if new_price > float(amt):
            return False
        return amt


if __name__ == "__main__":
    discount_first = DiscountFirst('INFVN', 'vnd')
    print(discount_first.get('one_year_credit')['discount_price'])
    print(discount_first.check_price(894000, 'one_year_credit'))
    print(discount_first.re_calulate_discount(500000, 'one_year_credit'))
    # print(register_new_plan('TEST', 'TELVI', {}, {}))
    print(create_info([1,2,3,4,5]))
