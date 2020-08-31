import logging

from discount.models import DiscountCode, UniqueDiscountCode
import copy
from elsawebsite.utils import s3
_PRICE_ = s3.price()
if not _PRICE_:
    logging.warning('Price is not loaded, using default')
PACKAGES = ["lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit", "one_month_credit"]

NEW_PACKAGES = {
    "two_years_credit": ["one_year_credit"] * 2,
}
ORDER_DESCRIPTION = {
    'vi': {
        "lifetime_membership": 'Khóa học nói tiếng Anh ELSA không giới hạn',
        "two_years_credit": 'Khóa học nói tiếng Anh ELSA 2 năm',
        "one_year_credit": 'Khóa học nói tiếng Anh ELSA 1 năm',
        "six_months_credit": 'Khóa học nói tiếng Anh ELSA 6 tháng',
        "three_months_credit": 'Khóa học nói tiếng Anh ELSA 3 tháng',
        "one_month_credit": 'Khóa học nói tiếng Anh ELSA 1 tháng',
    },
    'en': {_: _.replace('_', ' ').capitalize() for _ in PACKAGES},
    'ja': {
        "lifetime_membership": 'ELSA PRO: ライフタイム会員',
        "one_year_credit": 'ELSA PRO: 1年会員',
        "six_months_credit": 'ELSA PRO: 6ヶ月会員',
        "three_months_credit": 'ELSA PRO: 3ヶ月会員',
        "one_month_credit": 'ELSA PRO: 1ヶ月会員',
    },
    'id': {
        "lifetime_membership": 'ELSA Pro: Langganan Permanen',
        "one_year_credit": 'ELSA PRO: Langganan 1 Tahun',
        "six_months_credit": 'ELSA PRO: Langganan 6 Bulan',
        "three_months_credit": 'ELSA PRO: Langganan 3 Bulan',
        "one_month_credit": 'ELSA PRO: Langganan 1 Bulan',
    },
    'es': {
        "lifetime_membership": 'ELSA PRO: membresía de por vida',
        "one_year_credit": 'ELSA PRO: membresía de 1 año',
    },
    'br': {
        "one_year_credit": 'ELSA PRO: Assinatura de 1 ano',
        "three_months_credit": 'ELSA PRO: Assinatura de 3 meses',
        "one_month_credit": 'ELSA PRO: Assinatura de 1 meses',
    },
    'hi': {_: _.replace('_', ' ').capitalize()  for _ in PACKAGES},
}

ORDER_DESCRIPTION_SHORT = {
    'vi': {
        "lifetime_membership": 'Gói trọn đời',
        "two_years_credit": 'Gói 2 năm',
        "one_year_credit": 'Gói 1 năm',
        "six_months_credit": 'Gói 6 tháng',
        "three_months_credit": 'Gói 3 tháng',
        "one_month_credit": 'Gói 1 tháng',
    },
    'en': {_: _.replace('_', ' ').capitalize() for _ in PACKAGES}
}

if 'PACKAGES' not in _PRICE_:
    _PRICE_['PACKAGES'] = PACKAGES
PACKAGES = _PRICE_['PACKAGES']
if 'ORDER_DESCRIPTION' not in _PRICE_:
    _PRICE_['ORDER_DESCRIPTION'] = ORDER_DESCRIPTION
ORDER_DESCRIPTION = _PRICE_['ORDER_DESCRIPTION']
if 'ORDER_DESCRIPTION_SHORT' not in _PRICE_:
    _PRICE_['ORDER_DESCRIPTION_SHORT'] = ORDER_DESCRIPTION_SHORT
ORDER_DESCRIPTION_SHORT = _PRICE_['ORDER_DESCRIPTION_SHORT']


def create_info_new(*price):
    """
    To easily add price for new package
    """
    data = {}
    for i, package in enumerate(NEW_PACKAGES.keys()):
        data[package] = price[i]
    return data


def create_info(packages_info, price=()):
    data = {_: packages_info[i] for i, _ in enumerate(PACKAGES)}
    if price:
        return {
            **data,
            **create_info_new(*price)
        }
    return data


class Plans:
    DEFAULT_DISCOUNT_PLAN = {
        'vnd': 'TELVI',
        'usd': 'GLOBAL',
        'thb': 'BDSEACTH',
        'jpy': 'BASEJA',
        'Rp': 'BASEID',
        'brl': 'BASEBR'
    }
    ALL_DISCOUNT_PLAN = {
        'TELVI': {
            'lang': 'vi',
            'currency': 'vnd',
            'base_prices': create_info([9125000, 989000, 489000, 289000, 99000], (1978000, )),
            'discount_percent': create_info([79, 10, 0, 0, 0], (29, )),
            'discount_prices': create_info([1995000, 895000, 489000, 289000, 99000], (1395000, )),
            'usd': create_info([85.81, 38.56, 21.34, 12.46, 4.99], (59.87, )),
            'base_usd': create_info([392.48, 42.54, 21.34, 12.46, 4.99], (84.89, )),
        },
        'BDSEACTH': {
            'lang': 'th',
            'currency': 'thb',
            'base_prices': create_info([14865, 1599, 1599, 519, 199]),
            # 'discount_percent': create_info([79, 12.5, 50, 10, 10]),
            # 'discount_prices': create_info([2973, 1399, 799, 439, 169]),
            'discount_percent': create_info([79, 50, 50, 10, 10]),
            'discount_prices': create_info([2973, 799, 799, 439, 169]),
            # 'discount_percent': create_info([79, 30, 50, 10, 10]),
            # 'discount_prices': create_info([2973, 1120, 799, 439, 169]),
        },
        'BASEJA': {
            'lang': 'ja',
            'currency': 'jpy',
            'base_prices': create_info([54900, 5900, 3666, 1509, 538]),
            'discount_percent': create_info([79, 10, 0, 0, 0]),
            'discount_prices': create_info([10980, 5900, 3666, 1509, 538]),
        },
        'BASEID': {
            'lang': 'id',
            'currency': 'Rp',
            'base_prices': create_info([5470080, 588000, 588000, 178000, 178000]),
            'discount_percent': create_info([0, 0, 0, 0, 0]),
            'discount_prices': create_info([5470080, 588000, 588000, 178000, 178000]),
            'usd': create_info([340.65, 36.62, 36.62, 11.05, 11.05]),
            'base_usd': create_info([340.65, 36.62, 36.62, 11.05, 11.05])
        },
        'BASEIN': {
            'lang': 'hi',
            'currency': 'inr',
            'base_prices': create_info([25899, 3599, 3599, 1199, 499]),
            'discount_percent': create_info([0, 0, 0, 0, 0]),
            'discount_prices': create_info([25899, 3599, 3599, 1199, 499]),
            'usd': create_info([340.65, 47.35, 47.35, 15.77, 6.56]),
            'base_usd': create_info([340.65, 47.35, 47.35, 15.77, 6.56])
        },
        'GLOBAL': {
            'lang': 'en',
            'currency': 'usd',
            'base_prices': create_info([494.99, 74.99, 33.99, 13.99, 5.99]),
            'discount_percent': create_info([79, 40, 0, 0, 0]),
            'discount_prices': create_info([98.99, 44.99, 33.99, 13.99, 5.99]),
        },
        'GLOBALAFF': {
            'lang': 'en',
            'currency': 'usd',
            'base_prices': create_info([494.99, 74.9, 33.99, 13.99, 5.99]),
            'discount_percent': create_info([79, 40, 0, 0, 0]),
            'discount_prices': create_info([98.99, 44.99, 33.99, 13.99, 5.99]),
        },
        'BASEUS': {
            'lang': 'en',
            'currency': 'usd',
            'base_prices': create_info([494.99, 74.99, 33.99, 25.99, 11.99]),
            'discount_percent': create_info([79, 0, 0, 0, 0]),
                'discount_prices': create_info([98.99, 74.99, 33.99, 25.99, 11.99]),
        },
        'BASEBR': {
            'lang': 'br',
            'currency': 'brl',
            'base_prices': create_info([2674.98, 234.89, 183.69, 73.89, 31.89]),
            'discount_percent': create_info([0, 0, 0, 0, 0]),
            'discount_prices': create_info([2674.98, 234.89, 183.69, 73.89, 31.89]),
        },
    }

    if 'DEFAULT_DISCOUNT_PLAN' not in _PRICE_:
        _PRICE_['DEFAULT_DISCOUNT_PLAN'] = DEFAULT_DISCOUNT_PLAN
    DEFAULT_DISCOUNT_PLAN = _PRICE_['DEFAULT_DISCOUNT_PLAN']
    if 'ALL_DISCOUNT_PLAN' not in _PRICE_:
        _PRICE_['ALL_DISCOUNT_PLAN'] = ALL_DISCOUNT_PLAN
    ALL_DISCOUNT_PLAN = _PRICE_['ALL_DISCOUNT_PLAN']

    def __init__(self):
        # self.register()
        pass

    def register(self):
        self.register_new_plan('INFVN', 'TELVI')
        self.register_new_plan('INFID', 'BASEID')
        self.register_new_plan('INFIN', 'BASEIN')
        self.register_new_plan('INFJA', 'BASEJA',
                               discount_percent=create_info([79, 0, 0, 0, 0]),
                               discount_prices=create_info([10980, 5900, 3666, 1950, 900])
                               )
        self.register_new_plan('INFJPN1JA', 'BASEJA',
                               discount_percent=create_info([80, 20, 0, 0, 0]),
                               discount_prices=create_info([10980, 4720, 3666, 1950, 900])
                               )

        self.register_new_plan('INFOFRESH', 'INFJPN1JA',)

        self.register_new_plan('SSENSEI', 'INFJPN1JA',)

        self.register_new_plan('INFINFOJA', 'INFJPN1JA', )

        self.register_new_plan('INFSUMSJA', 'INFJPN1JA', )

        self.register_new_plan('INFEN', 'GLOBAL',
                               discount_percent=create_info([79, 40, 0, 0, 0]),
                               discount_prices=create_info([98.99, 44.99, 33.99, 13.99, 5.99])
                               )
        self.register_new_plan('INFES', 'GLOBAL',
                               discount_percent=create_info([79, 40, 0, 0, 0]),
                               discount_prices=create_info([98.99, 44.99, 33.99, 13.99, 5.99])
                               )
        self.register_new_plan('INFBR', 'BASEBR')

        self.register_new_plan('STUDENTVN', 'INFVN')
        self.register_new_plan('STUDENTID', 'INFID')
        self.register_new_plan('STUDENTJA', 'INFJA')
        self.register_new_plan('STUDENTEN', 'INFEN')
        self.register_new_plan('STUDENTIN', 'INFIN')

        self.register_new_plan('APPVI', 'TELVI')
        self.register_new_plan('BD', 'TELVI')
        self.register_new_plan('TELVI01', 'TELVI')

        self.register_new_plan('BDUNYTH', 'BDSEACTH',
                               discount_percent=create_info([79, 20, 50, 25, 25]),
                               discount_prices=create_info([2973, 1289, 799, 389, 149]),
                               # discount_percent=create_info([79, 50, 50, 25, 25]),
                               # discount_prices=create_info([2973, 799, 799, 389, 149]),
                               # discount_percent=create_info([79, 30, 50, 10, 10]),
                               # discount_prices=create_info([2973, 1120, 799, 439, 169]),
                               )
        self.register_new_plan('VNSNP', 'TELVI',
                               # discount_percent=create_info([67, 10, 0, 0, 0]),
                               # discount_prices=create_info([2995000, 895000, 489000, 289000, 99000]),
                               # usd=create_info([128.77, 38.56, 21.34, 12.46, 4.99])
                               )
        self.register_new_plan('APPVI', 'VNSNP')
        self.register_new_plan('EMAVIEM', 'VNSNP')
        self.register_new_plan('EMAVIHO', 'VNSNP')
        self.register_new_plan('EMAVIWE', 'VNSNP')

        self.register_new_plan('TELVIGOOGLE', 'TELVI',
                               discount_percent=create_info([79, 20, 10, 0, 0]),
                               discount_prices=create_info([1995000, 795000, 439000, 289000, 99000])
                            #    discount_prices=create_info([1995000, 692000, 439000, 289000, 99000])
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
        self.register_new_plan('AFFEN', 'GLOBALAFF', 
                                discount_percent=create_info([79, 0, 0, 0, 0]),
                                discount_prices=create_info([98.99, 44.99, 33.99, 13.99, 5.99])
                            )
        self.register_new_plan('AFFES', 'GLOBALAFF', 
                                discount_percent=create_info([79, 40, 0, 0, 0]),
                                discount_prices=create_info([98.99, 44.99, 33.99, 13.99, 5.99])
                            )

        self.register_new_plan('AFFBR', 'BASEBR')

        self.register_new_plan('WEBENPRO', 'GLOBAL',
                                discount_percent=create_info([79, 40, 0, 0, 0]),
                                discount_prices=create_info([98.99, 44.99, 33.99, 13.99, 5.99])
                            )

        self.register_new_plan('WEBINPRO', 'WEBENPRO')
        self.register_new_plan('WEBIDPRO', 'WEBENPRO')
        self.register_new_plan('WEBJAPRO', 'WEBENPRO')
        # self.register_new_plan('WEBJAPRO', 'WEBENPRO')
        self.register_new_plan('WEBJAPRO', 'BASEJA',
                               discount_percent=create_info([80, 0, 0, 0, 0]),
                               discount_prices=create_info([10980, 5900, 3666, 1950, 900])
                               )
        self.register_new_plan('WEBUSPRO', 'BASEUS')
        self.register_new_plan('WEBVIPRO', 'TELVI',
                               discount_percent=create_info([79, 10, 10, 0, 0]),
                               discount_prices=create_info([1995000, 895000, 439000, 289000, 99000])
                              )
        self.register_new_plan('REFVI', 'TELVI')
        self.register_new_plan('INFRACHELUS', 'BASEUS',
                               discount_percent=create_info([80, 30, 0, 0, 0]),
                               discount_prices=create_info([98.99, 52.99, 33.99, 25.99, 11.99]),
                               )
        self.register_new_plan('INFRACHELEN', 'GLOBAL',
                               discount_percent=create_info([80, 30, 0, 0, 0]),
                               discount_prices=create_info([98.99, 31.99, 33.99, 13.99, 5.99])
                               )
        self.register_new_plan('INFRACHELVI', 'TELVI',
                               discount_percent=create_info([80, 30, 10, 0, 0]),
                               discount_prices=create_info([1995000, 689000, 439000, 289000, 99000]),
                               usd=create_info([85.81, 29.78, 21.34, 12.46, 4.99]),
                               )
        self.register_new_plan('INFRACHELJA', 'BASEJA',
                               discount_percent=create_info([80, 30, 0, 0, 0]),
                               discount_prices=create_info([10980, 4100, 3666, 1950, 900])
                               )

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
    def __init__(self, discount_code, currency):
        s3.price()
        if discount_code not in plans.ALL_DISCOUNT_PLAN:
            if currency not in plans.DEFAULT_DISCOUNT_PLAN:
                currency = 'vnd'
            discount_code = plans.DEFAULT_DISCOUNT_PLAN[currency]
        self.currency = currency
        self.plan = plans.ALL_DISCOUNT_PLAN[discount_code]

    def get(self, membership):
        lang = self.plan['lang']
        return {
            'membership': membership,
            'order_description': ORDER_DESCRIPTION.get(lang, ORDER_DESCRIPTION['en'])[membership],
            'base_price': self.plan['base_prices'].get(membership, 0),
            'discount_percent': self.plan['discount_percent'].get(membership, '0'),
            'discount_price': self.plan['discount_prices'].get(membership, 0),
            'order_description_short': ORDER_DESCRIPTION_SHORT.get(lang, ORDER_DESCRIPTION_SHORT['en'])[membership],
            'usd': self.plan.get('usd', {}).get(membership, 0),
            'base_usd': self.plan.get('base_usd', {}).get(membership, 0),
        }

    def check_price(self, price, membership):
        """
        Return true value of price if price is missing
        if price presence but incorrect, return False
        :param price:
        :param membership:
        :return:
        """
        if self.currency == 'usd' and 'usd' in self.plan:
            amount_order = self.get(membership)['usd']
        else:
            amount_order = self.get(membership)['discount_price']
        if not price:
            price = amount_order
        if float(amount_order) > float(price):
            return False
        return price

    def get_price_info(self, amt, membership):
        _ = self.get(membership)
        if self.currency == 'usd' and 'usd' in self.plan:
            return _['usd'], _['base_usd']
        return _['discount_price'], _['base_price']

    def re_calulate_discount(self, amt, membership):
        _ = self.get(membership)
        if self.currency == 'usd' and 'usd' in self.plan:
            discount_price = _['usd']
            return 100 - (100 - _['discount_percent']) * amt / discount_price
        base_price = self.get(membership)['base_price']
        return 100 - round(100 * float(amt)/float(base_price))


class DiscountSecond:
    """
    Discount code that apply on real price offer to user
    """
    def __init__(self, price_reducing_second_code, used=False, method='', membership='', price='', prefix='', lead_source=''):
        _ = price_reducing_second_code.split('-')
        if len(_) == 2:
            discount_code, unique_code = _
            is_used, is_using = UniqueDiscountCode.is_used(unique_code)
            if not used and (is_used or is_using):
                self.code = None
                return
            else:
                self.code = DiscountCode.get(code=discount_code)
                if self.code:
                    if used:
                        UniqueDiscountCode.mark_used(unique_code,
                                                     discount_code=discount_code,
                                                     method=method,
                                                     membership=membership,
                                                     price=price, prefix=prefix, lead_source=lead_source)
                    else:
                        UniqueDiscountCode.start_using(unique_code)
                return
        else:
            discount_code = price_reducing_second_code
            self.code = DiscountCode.get(code=discount_code)
            if self.code and self.code.is_unique():
                self.code = None

    def price(self, discount_code, currency, membership):
        _discount_first = DiscountFirst(discount_code, currency).get(membership)
        if self.code.using_base_price():
            if currency == 'usd' and _discount_first['base_usd']:
                price = _discount_first['base_usd']
            else:
                price = _discount_first['base_price']
        else:
            if currency == 'usd' and _discount_first['usd']:
                price = _discount_first['usd']
            else:
                price = _discount_first['discount_price']
                
        if '.' in str(price):
            decimal_len = len(str(price).rsplit('.', 1)[-1])
            return round(self.code.apply_discount(float(price), membership)[membership], decimal_len)
        return round(self.code.apply_discount(float(price), membership)[membership])

    def check_price(self, amt, discount_code, currency, membership):
        new_price = self.price(discount_code, currency, membership)
        if new_price > float(amt):
            return False
        return amt


class Discount:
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
        'INFRACHELEN': {
            'method': 'paypal',
            'condition': [{
                'membership': 'lifetime_membership',
                'quantity': 1
            }],
            'promo': [{
                'membership': 'three_months_credit',
                'quantity': 1
            }]
        },
    }
    if 'BUY1GET1' not in _PRICE_:
        _PRICE_['BUY1GET1'] = BUY1GET1
    BUY1GET1 = _PRICE_['BUY1GET1']

    def __init__(self):
        # self.register()
        pass

    def register(self):
        self.register_new_plan('INFRACHELUS', 'INFRACHELEN')
        self.register_new_plan('INFRACHELVI', 'INFRACHELEN')
        self.register_new_plan('INFRACHELJA', 'INFRACHELEN')

    def register_new_plan(self, code, parent_plan):
        self.BUY1GET1[code] = copy.deepcopy(self.BUY1GET1[parent_plan])
        return self.BUY1GET1

    def check_buy1get1(self, discount_code, membership, quantity):
        s3.price()
        if discount_code in self.BUY1GET1:
            condition = self.BUY1GET1[discount_code]['condition'][0]
            if membership in condition['membership'] and int(quantity) >= condition['quantity']:
                return self.BUY1GET1[discount_code]['promo']
        return []


BUY1GET1 = Discount()

if __name__ == "__main__":
    discount_first = DiscountFirst('INFVN', 'usd')
    print(discount_first.get('one_year_credit')['discount_price'])
    print(discount_first.check_price(894000, 'one_year_credit'))
    print(discount_first.re_calulate_discount(4.01, 'one_month_credit'))
    # print(register_new_plan('TEST', 'TELVI', {}, {}))
    print(create_info([1,2,3,4,5]))
