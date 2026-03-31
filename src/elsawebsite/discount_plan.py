"""Handle discount plans. Data comes from s3 config file (see .utils.s3):
PACKAGES = ["lifetime_membership",
            "one_year_credit",
            "six_months_credit",
            "three_months_credit",
            "one_month_credit",
            "two_years_credit"]
ORDER_DESCRIPTION = {
    'en': {_: _.replace('_', ' ').capitalize() for _ in PACKAGES},
    ...
}
...
"""
import logging
import re

from discount.models import DiscountCode, UniqueDiscountCode
import copy
from elsawebsite.utils import s3


_PRICE_ = s3.price()
PACKAGES = _PRICE_['PACKAGES']
ORDER_DESCRIPTION = _PRICE_['ORDER_DESCRIPTION']
ORDER_DESCRIPTION_SHORT = _PRICE_['ORDER_DESCRIPTION_SHORT']

OXFORD_BOOKS = {
    '1': 'Oxford Starter',
    '2': 'Oxford Elementary',
    '3': 'Oxford Pre-Intermediate',
    '4': 'Oxford Intermediate',
    '5': 'Oxford Upper-Intermediate',
    '6': 'Oxford Advanced',
    'ALL': 'Oxford All Books'
}


def create_info(packages_info):
    data = {_: packages_info[i] for i, _ in enumerate(PACKAGES) if len(packages_info) > i}
    return data


class Plans:
    """ Discount plans data:
    DEFAULT_DISCOUNT_PLAN = {
        'usd': 'GLOBAL',
        ...
    }
    ALL_DISCOUNT_PLAN = {
        'GLOBAL': {
            'lang': 'en',
            'currency': 'usd',
            'base_prices': create_info([494.99, 74.99, 33.99, 13.99, 5.99]),
            'discount_percent': create_info([79, 40, 0, 0, 0]),
            'discount_prices': create_info([98.99, 44.99, 33.99, 13.99, 5.99]),
        },
        ...
    }
    TODO: multi lang on one discount?
    """

    DEFAULT_DISCOUNT_PLAN = _PRICE_['DEFAULT_DISCOUNT_PLAN']
    ALL_DISCOUNT_PLAN = _PRICE_['ALL_DISCOUNT_PLAN']

    def __init__(self):
        # self.register()
        pass

    def register(self):
        pass

    def register_new_plan(self, code, parent_plan, discount_prices=None, discount_percent=None, usd=None):
        self.ALL_DISCOUNT_PLAN[code] = copy.deepcopy(self.ALL_DISCOUNT_PLAN[parent_plan])
        if discount_prices:
            self.ALL_DISCOUNT_PLAN[code].update({
                'discount_prices': discount_prices,
            })
        if discount_percent:
            self.ALL_DISCOUNT_PLAN[code].update({
                'discount_percent': discount_percent,
            })
        if usd:
            self.ALL_DISCOUNT_PLAN[code].update({
                'usd': usd,
            })
        return self.ALL_DISCOUNT_PLAN


plans = Plans()


class DiscountFirst:
    """
    The real price offer to user
    """
    def __init__(self, discount_code, currency=None):
        self.input_discount_code = discount_code
        s3.price()
        self.discount_code = discount_code
        if discount_code not in plans.ALL_DISCOUNT_PLAN:
            logging.warning(f'ALL_DISCOUNT_PLAN: Missing discount_code {discount_code}')
            discount_code = self.get_default_discount_code(currency)
        self.plan = plans.ALL_DISCOUNT_PLAN[discount_code]
        # self.currency = currency
        self.currency = self.plan['currency']

    @staticmethod
    def get_default_discount_code(currency):
        if currency not in plans.DEFAULT_DISCOUNT_PLAN:
            logging.warning(f'DEFAULT_DISCOUNT_PLAN: Missing default currency {currency}')
            currency = 'usd'
        discount_code = plans.DEFAULT_DISCOUNT_PLAN[currency]
        return discount_code

    @classmethod
    def get_instance(cls, discount_code):
        if discount_code not in plans.ALL_DISCOUNT_PLAN:
            return None
        return cls(discount_code)

    def get_membership_for_description(self, membership):

        match = re.match(r'^x(\d+):(.+)$', membership)
        if match:
            return match.group(2)
        return membership

    def get(self, membership):
        lang = self.plan['lang']

        # Try to get membership from family plan (x[...]:{membership})
        description_membership = self.get_membership_for_description(membership)
        if description_membership in ORDER_DESCRIPTION.get(lang, {}):
            order_description = ORDER_DESCRIPTION.get(lang, {}).get(description_membership, description_membership.replace('_', ''))
        else:
            order_description = ORDER_DESCRIPTION['en'].get(description_membership, description_membership.replace('_', ''))
            logging.warning(f'Order description unavailable lang={lang} membership={description_membership} plan={self.plan}'
                            f'ORDER_DESCRIPTION={ORDER_DESCRIPTION.get(lang)}')
        if not self.plan['discount_prices'].get(membership):
            logging.warning(f'Missing membership {membership} on {self.plan} | '
                            f'{self.input_discount_code} {self.discount_code}')
            raise ValueError(f'Missing price for {membership} {self.input_discount_code} {self.discount_code}')

        if 'first_cycle_percent' in self.plan and membership in self.plan['first_cycle_percent']:
            first_cycle_percent = self.plan['discount_percent'][membership]
        else:
            first_cycle_percent = 0

        if 'first_cycle_prices' in self.plan and membership in self.plan['first_cycle_prices']:
            first_cycle_price = self.plan['first_cycle_prices'][membership]
        else:
            first_cycle_price = 0

        # TODO: using default code for missing membership
        data = {
            'currency': self.plan['currency'],
            'membership': membership,
            'order_description': order_description,
            'base_price': self.plan['base_prices'][membership],
            'discount_percent': self.plan['discount_percent'][membership],
            'discount_price': self.plan['discount_prices'][membership],
            'first_cycle_percent': first_cycle_percent,
            'first_cycle_price': first_cycle_price,
            'order_description_short': ORDER_DESCRIPTION_SHORT.get(lang, ORDER_DESCRIPTION_SHORT['en']).get(membership, membership.replace('_', '')),
        }
        if 'usd' in self.plan:
            data['usd'] = self.plan['usd'][membership]
            data['base_usd'] = self.plan['base_usd'][membership]
        elif self.plan['currency'] == 'usd':
            data['usd'] = self.plan['discount_prices'][membership]
            data['base_usd'] = self.plan['base_prices'][membership]
        return data

    def check_price(self, price, membership):
        """
        Return true value of price if price is missing
        if price presence but incorrect, return False
        :param price:
        :param membership:
        :return:
        """
        if self.currency == 'usd':
            amount_order = self.get(membership)['usd']
        else:
            amount_order = self.get(membership)['discount_price']
        if not price:
            price = amount_order
        if float(amount_order) == 0:
            # TODO: return False but notify Slack
            raise ValueError(f'Missing price for {membership} {self.input_discount_code} {self.discount_code}')
        if abs(float(amount_order) - float(price))/float(amount_order) > 0.01:
            return False
        return price

    def check_membership(self, price, membership):
        """
        if price missing or presence but incorrect, return False
        :param price:
        :param membership:
        :return:
        """
        try:
            # print(self.get(membership))
            if self.currency == 'usd' and 'usd' in self.plan:
                amount_order = self.get(membership)['usd']
            else:
                amount_order = self.get(membership)['discount_price']
            if not price:
                return False
            if float(amount_order) == 0:
                # TODO: return False but notify Slack
                raise ValueError(f'Missing price for {membership} {self.input_discount_code} {self.discount_code}')
            if abs(float(amount_order) - float(price))/float(amount_order) > 0.01:
                return False
            return True
        except:
            logging.exception(f'check_membership {price}, {membership} {self.discount_code} {self.currency}')
            return False

    def get_price_info(self, amt, membership):
        _ = self.get(membership)
        if self.currency == 'usd' and 'usd' in self.plan:
            return _['usd'], _['base_usd']
        return _['discount_price'], _['base_price']

    def re_calulate_discount(self, amt, membership):
        _ = self.get(membership)
        if self.currency == 'usd' and 'usd' in self.plan:
            discount_price = _['usd']
            return 100 - (100 - float(_['discount_percent'])) * float(amt) / float(discount_price)
        base_price = self.get(membership)['base_price']
        return 100 - round(100 * float(amt)/float(base_price))


class DiscountSecond:
    """
    Discount code that apply on real price offer to user
    """
    discount_code = ''
    unique_code = ''
    available = True
    code = None
    calculating_code = None
    discount_first = None

    def __init__(self, price_reducing_second_code):
        # Detect discount_code and unique_code
        calculating_code = None
        _ = UniqueDiscountCode.split(price_reducing_second_code)
        if len(_) == 2:
            discount_code, unique_code = _
        else:
            discount_code = price_reducing_second_code
            calculating_code = DiscountCode.get(code=discount_code)
            self.calculating_code = calculating_code
            self.code = calculating_code
            if self.code:  # code is normal discount code
                if self.code.is_unique():
                    # not allow (is_unique=True) normal discount code being applied directly
                    self.available = False
                    self.code = None
                #   So now we knew user applied a normal discount code (not unique discount code)
                self.discount_code = discount_code
                return
            else:   # code is unique discount code
                unique_code = price_reducing_second_code

        # checking if the unique code existed
        _ = UniqueDiscountCode.get_dicount(unique_code)
        if _:
            discount_code, is_unique_code_used, is_unique_code_using = _
        else:  # not exist
            self.available = False
            self.code = None
            return

        #  So now we knew the code is unique code and it existed -> save
        self.discount_code = discount_code
        self.unique_code = unique_code
        if calculating_code is None:
            calculating_code = DiscountCode.get(code=discount_code)
        self.calculating_code = calculating_code
        self.code = calculating_code
        if is_unique_code_used or is_unique_code_using:
            self.available = False
            self.code = None
            return

    def mark_unique_code_used(self, method='', membership='', price='', prefix='', lead_source=''):
        if self.unique_code:
            # TODO: mark used only if amount reduced
            UniqueDiscountCode.mark_used(self.unique_code,
                                         discount_code=self.discount_code,
                                         method=method,
                                         membership=membership,
                                         price=price, prefix=prefix, lead_source=lead_source)

    def start_using_unique_code(self):
        if self.unique_code:
            UniqueDiscountCode.start_using(self.unique_code)

    def format_discount_price(self, reduce_price, currency, price):
        if currency.lower() == 'usd':
            decimal_len = 2
            return round(reduce_price, decimal_len)
        if '.' in str(price):
            decimal_len = len(str(price).rsplit('.', 1)[-1])
            return round(reduce_price, decimal_len)
        if currency.lower() == 'vnd':
            return round(reduce_price, -3)
        return round(reduce_price)

    def price_combo(self, currency, membership, price):
        if self.calculating_code.using_base_price():
            return price
        else:
            if currency == 'usd':
                reduce_price = self.calculating_code.apply_discount_percent_only(float(price), membership)[membership]
            else:
                reduce_price = self.calculating_code.apply_discount(float(price), membership)[membership]
        return self.format_discount_price(reduce_price, currency, price)

    def price(self, discount_code, currency, membership):
        _discount_first = DiscountFirst(discount_code, currency).get(membership)
        if self.calculating_code.using_base_price():
            if currency == 'usd' and _discount_first['base_usd']:
                price = _discount_first['base_usd']
                _discount_price = _discount_first['usd']
            else:
                price = _discount_first['base_price']
                _discount_price = _discount_first['discount_price']
        else:
            if currency == 'usd' and _discount_first['usd']:
                price = _discount_first['usd']
                _discount_price = _discount_first['usd']
            else:
                price = _discount_first['discount_price']
                _discount_price = _discount_first['discount_price']
        if _discount_first['currency'] != 'usd' and currency == 'usd':
            reduce_price = self.calculating_code.apply_discount_percent_only(float(price), membership)[membership]
        else:
            reduce_price = self.calculating_code.apply_discount(float(price), membership)[membership]
        # Make sure reduce price is not large than discount price
        reduce_price = min(float(_discount_price), reduce_price)
        # print(price, reduce_price)
        return self.format_discount_price(reduce_price, currency, price)

    def check_price(self, amt, discount_code, currency, membership):
        new_price = self.price(discount_code, currency, membership)
        _amt = float(amt)
        if '.' in str(new_price):
            decimal_len = len(str(new_price).rsplit('.', 1)[-1])
            _amt = round(float(amt), decimal_len)
        # if new_price > round(float(amt), decimal_len):
        if abs(float(new_price) - _amt) / float(new_price) > 0.01:
            return False
        return amt


class Discount:
    """Extra promotion data:
    BUY1GET1 = {
        'INFKINYJA': {
            'method': 'paypal',
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'one_year_credit',
                'quantity': 1
            }]
        },
        ...
    }
    """

    BUY1GET1 = _PRICE_['BUY1GET1']
    BUY1GET1.update({
        'KOLVN': {
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            },{
                'membership': 'six_months_credit',
                'quantity': 1
            },{
                'membership': 'one_year_credit',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'oxford_starter',
                'quantity': 1
            },{
                'membership': 'oxford_starter',
                'quantity': 1
            },{
                'membership': 'oxford_starter',
                'quantity': 1
            }]
        },
        'KOLVN1': {
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }, {
                'membership': 'six_months_credit',
                'quantity': 1
            }, {
                'membership': 'one_year_credit',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'oxford_elementary',
                'quantity': 1
            }, {
                'membership': 'oxford_elementary',
                'quantity': 1
            }, {
                'membership': 'oxford_elementary',
                'quantity': 1
            }]
        },
        'KOLVN2': {
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }, {
                'membership': 'six_months_credit',
                'quantity': 1
            }, {
                'membership': 'one_year_credit',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'oxford_pre_intermediate',
                'quantity': 1
            }, {
                'membership': 'oxford_pre_intermediate',
                'quantity': 1
            }, {
                'membership': 'oxford_pre_intermediate',
                'quantity': 1
            }]
        },
        'KOLVN3': {
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }, {
                'membership': 'six_months_credit',
                'quantity': 1
            }, {
                'membership': 'one_year_credit',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'oxford_intermediate',
                'quantity': 1
            }, {
                'membership': 'oxford_intermediate',
                'quantity': 1
            }, {
                'membership': 'oxford_intermediate',
                'quantity': 1
            }]
        },
        'KOLVN4': {
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }, {
                'membership': 'six_months_credit',
                'quantity': 1
            }, {
                'membership': 'one_year_credit',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'oxford_upper_intermediate',
                'quantity': 1
            }, {
                'membership': 'oxford_upper_intermediate',
                'quantity': 1
            }, {
                'membership': 'oxford_upper_intermediate',
                'quantity': 1
            }]
        },
        'KOLVN5': {
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }, {
                'membership': 'six_months_credit',
                'quantity': 1
            }, {
                'membership': 'one_year_credit',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'oxford_advanced',
                'quantity': 1
            }, {
                'membership': 'oxford_advanced',
                'quantity': 1
            }, {
                'membership': 'oxford_advanced',
                'quantity': 1
            }]
        },
    })

    def __init__(self):
        # self.register()
        pass

    def register(self):
        pass

    def register_new_plan(self, code, parent_plan):
        self.BUY1GET1[code] = copy.deepcopy(self.BUY1GET1[parent_plan])
        return self.BUY1GET1

    def check_buy1get1(self, discount_code, membership, quantity, method=''):
        s3.price()
        self.BUY1GET1.update({
            'KOLVN': {
                'condition': [{
                    'membership': 'lifetime_membership',
                    'quantity': 1
                }, {
                    'membership': 'six_months_credit',
                    'quantity': 1
                }, {
                    'membership': 'one_year_credit',
                    'quantity': 1
                }],
                'promo': [{
                    'membership': 'oxford_starter',
                    'quantity': 1
                }, {
                    'membership': 'oxford_starter',
                    'quantity': 1
                }, {
                    'membership': 'oxford_starter',
                    'quantity': 1
                }]
            },
            'KOLVN1': {
                'condition': [{
                    'membership': 'lifetime_membership',
                    'quantity': 1
                }, {
                    'membership': 'six_months_credit',
                    'quantity': 1
                }, {
                    'membership': 'one_year_credit',
                    'quantity': 1
                }],
                'promo': [{
                    'membership': 'oxford_elementary',
                    'quantity': 1
                }, {
                    'membership': 'oxford_elementary',
                    'quantity': 1
                }, {
                    'membership': 'oxford_elementary',
                    'quantity': 1
                }]
            },
            'KOLVN2': {
                'condition': [{
                    'membership': 'lifetime_membership',
                    'quantity': 1
                }, {
                    'membership': 'six_months_credit',
                    'quantity': 1
                }, {
                    'membership': 'one_year_credit',
                    'quantity': 1
                }],
                'promo': [{
                    'membership': 'oxford_pre_intermediate',
                    'quantity': 1
                }, {
                    'membership': 'oxford_pre_intermediate',
                    'quantity': 1
                }, {
                    'membership': 'oxford_pre_intermediate',
                    'quantity': 1
                }]
            },
            'KOLVN3': {
                'condition': [{
                    'membership': 'lifetime_membership',
                    'quantity': 1
                }, {
                    'membership': 'six_months_credit',
                    'quantity': 1
                }, {
                    'membership': 'one_year_credit',
                    'quantity': 1
                }],
                'promo': [{
                    'membership': 'oxford_intermediate',
                    'quantity': 1
                }, {
                    'membership': 'oxford_intermediate',
                    'quantity': 1
                }, {
                    'membership': 'oxford_intermediate',
                    'quantity': 1
                }]
            },
            'KOLVN4': {
                'condition': [{
                    'membership': 'lifetime_membership',
                    'quantity': 1
                }, {
                    'membership': 'six_months_credit',
                    'quantity': 1
                }, {
                    'membership': 'one_year_credit',
                    'quantity': 1
                }],
                'promo': [{
                    'membership': 'oxford_upper_intermediate',
                    'quantity': 1
                }, {
                    'membership': 'oxford_upper_intermediate',
                    'quantity': 1
                }, {
                    'membership': 'oxford_upper_intermediate',
                    'quantity': 1
                }]
            },
            'KOLVN5': {
                'condition': [{
                    'membership': 'lifetime_membership',
                    'quantity': 1
                }, {
                    'membership': 'six_months_credit',
                    'quantity': 1
                }, {
                    'membership': 'one_year_credit',
                    'quantity': 1
                }],
                'promo': [{
                    'membership': 'oxford_advanced',
                    'quantity': 1
                }, {
                    'membership': 'oxford_advanced',
                    'quantity': 1
                }, {
                    'membership': 'oxford_advanced',
                    'quantity': 1
                }]
            },
        })
        if discount_code in self.BUY1GET1:
            if not self.BUY1GET1[discount_code].get('method') or self.BUY1GET1[discount_code]['method'].lower() == method.lower():
                for i in range(len(self.BUY1GET1[discount_code]['condition'])):
                    condition = self.BUY1GET1[discount_code]['condition'][i]
                    if membership in condition['membership'] and int(quantity) >= condition['quantity']:
                        return [self.BUY1GET1[discount_code]['promo'][i]]
        return []


BUY1GET1 = Discount()

if __name__ == "__main__":
    discount_first = DiscountFirst('INFVN', 'usd')
    print(discount_first.get('one_year_credit')['discount_price'])
    print(discount_first.check_price(894000, 'one_year_credit'))
    print(discount_first.re_calulate_discount(4.01, 'one_month_credit'))
    # print(register_new_plan('TEST', 'TELVI', {}, {}))
    print(create_info([1,2,3,4,5]))
