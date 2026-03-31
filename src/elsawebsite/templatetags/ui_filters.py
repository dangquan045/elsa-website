import logging
import os
import random
import re
from decimal import Decimal
from django import template
from django.conf import settings
from django.template.defaultfilters import stringfilter
from django.utils.safestring import mark_safe

from configuration.data import configuration, CONFIGURATION_DEV
from elsawebsite.utils.voucher_util import product_code_to_product_type

register = template.Library()
logger = logging.getLogger(__name__)

ORIGINAL_PRICE_MAP = {
    'IN': {
        '$29.99': 'INR 20,00',
        '$399.99': 'INR 28,500'
    },
    'TH': {
        '$494.99': '฿ 14,989',
        '$74.99': '฿ 1,599',
        '$44.99': '฿ 1,599'  # lower global price, map to same thai price
    },
    'US': {
        '$494.99': '$494.99',
        '$44.99': '$74.99'
    }
}

DISCOUNT_PRICE_MAP = {
    'IN': {
        '$23.99': 'INR 1,599',
        '$79.99': 'INR 5,699'
    },
    'TH': {
        '$98.99': '฿ 2,973',
        '$59.99': '฿ 1,439',
        '$35.99': '฿ 1,439'  # lower global price, map to same thai price
    },
    'US': {
        '$98.99': '$98.99',
        '$35.99': '$59.99'
    }
}
CUSTOM_COUNTRY_LIST = ['IN', 'TH', 'US']


@register.filter
@stringfilter
def convert_original_price(value, country):
    if country in CUSTOM_COUNTRY_LIST:
        return ORIGINAL_PRICE_MAP[country][value]
    return value


@register.filter
@stringfilter
def convert_discount_price(value, country):
    if country in CUSTOM_COUNTRY_LIST:
        return DISCOUNT_PRICE_MAP[country][value]
    return value


@register.filter()
def currency(value, _currency):
    # switcher = {
    # 	'vnd': lambda value: "%sĐ" % (value),
    # 	'usd': lambda value: "$%s" % (value),
    # 	'jpy': lambda value: "¥%s" % (value),
    # 	'Rp': lambda value: "Rp %s" % (value),
    # 	'inr': lambda value: "INR %s" % (value),
    # 	'brl': lambda value: "R$%s" % (value),
    # 	'thb': lambda value: "฿%s" % (value),
    # 	'cad': lambda value: "C$%s" % (value),
    # }
    # return switcher.get(currency)(value) if currency in switcher else f'{value} {currency}'
    currencies_json = get_currency_json()
    try:
        currencies_json['usd']["symbol"] = '$'
    except:
        pass
    currency_obj = currencies_json.get(_currency)
    if currency_obj:
        if currency_obj['currency_code'] == 'brl':
            value = locale_format_price(value, 'brl')
        gap = ""
        if currency_obj['has_space']:
            gap = " "
        if currency_obj['left_or_right'] == 'left':
            currency_string = f'{currency_obj["symbol"]}{gap}{value}'
        else:
            currency_string = f'{value}{gap}{currency_obj["symbol"]}'
    else:
        currency_string = f'{value} {_currency.upper()}'

    return currency_string


@register.filter()
def currency_v2(value, _currency):
    if _currency.lower() == 'vnd':
        value = f"{round(float(value) / 1000)}K"
        return value
    return currency(value, _currency)


def get_currency_json():
    try:
        from elsawebsite.utils.s3 import price
        data = price()
        return data['CURRENCY']
    except:
        logger.warning(
            'Can not get currency'
        )
        return {}


@register.filter()
def remove_trailing_zero(value):
    return int(value) if value.is_integer() else value


@register.filter()
def get_item(obj, field_name):
    try:
        return obj[field_name]
    except (TypeError, KeyError):
        try:
            return getattr(obj, field_name)
        except AttributeError:
            return None


@register.filter()
def split_voucher(voucher_and_description):
    return voucher_and_description.split(' (')[0]


@register.filter()
def split_description(voucher_and_description):
    _ = voucher_and_description.split(' (')
    if len(_) == 1:
        return ''
    return _[1].split(')')[0]


def valid_numeric(arg):
    if isinstance(arg, (int, float, Decimal)):
        return arg
    try:
        return int(arg)
    except ValueError:
        return float(arg)


def handle_float_decimal_combinations(value, arg, operation):
    if isinstance(value, float) and isinstance(arg, Decimal):
        logger.warning(
            'Unsafe operation: {0!r} {1} {2!r}.'.format(value, operation, arg)
        )
        value = Decimal(str(value))
    if isinstance(value, Decimal) and isinstance(arg, float):
        logger.warning(
            'Unsafe operation: {0!r} {1} {2!r}.'.format(value, operation, arg)
        )
        arg = Decimal(str(arg))
    return value, arg


@register.filter
def mul(value, arg):
    """Multiply the arg with the value."""

    try:
        nvalue, narg = handle_float_decimal_combinations(
            valid_numeric(value), valid_numeric(arg), '*'
        )
        return nvalue * narg
    except (ValueError, TypeError):
        try:
            return value * arg
        except Exception:
            return ''


@register.filter
def division(value, arg):
    """Division the arg with the value."""
    try:
        return int(round(value / arg))
    except Exception:
        return ''


@register.filter
def divisionByMonth(value, arg):
    """Division the arg with the value."""
    try:
        return float(round((float(value) / float(arg)), 2))
    except Exception:
        return ''


@register.filter
def compare_monthly_prices(value1, value2):
    try:
        return int(round(((value2 - value1) / value2) * 100, 0))
    except Exception:
        return ''


@register.simple_tag
def string_replace(s, *args):
    try:
        x = s
        for idx, val in enumerate(args):
            if idx % 2:
                x = x.replace(args[idx - 1], val)
        return mark_safe(x)
    except Exception:
        return ''


@register.filter
def add_base_price(str, price):
    try:
        return str.replace('base_price', price)
    except Exception:
        return ''


@register.filter
def add_discount_price(str, price):
    try:
        return str.replace('discount_price', price)
    except Exception:
        return ''


@register.filter
def subtract(value1, value2):
    try:
        result = round((value1 - value2), 2)
        if result == int(result):
            return int(result)
        return result
    except Exception:
        return ''


@register.filter()
def get_best_discount(prices, _setting):
    best = 0
    for membership in _setting:
        if membership in prices['base_prices']:
            best = max(best, prices['base_prices'][membership] - prices['discount_prices'][membership])
    return round(best)


@register.filter()
def locale_format_price(price, currency_code):
    try:
        if type(price) == str:
            price = float(price.replace(',', ''))  # 1,234.56 -> 1234.56
        if currency_code == 'brl':
            fmt_str = '{:,.0f}'  # 1234.00 -> 1,234
            if price % 1.0 != 0:
                fmt_str = '{:,.2f}'  # 1234.56 -> 1,234.56
            numbers = fmt_str.format(price).replace(',', 'x').replace('.', ',').replace('x', '.')  # 1,234.56 -> 1.234,56
            return numbers
        else:
            return price
    except Exception as e:
        logger.warning(f"locale_format_price {str(e)}")
        return price


@register.filter(name='sort')
def listsort(x):
    return {k: v for k, v in sorted(x.items(), key=lambda item: item[1], reverse=True)}


@register.filter()
def env(key):
    return os.environ.get(key, None) or getattr(settings, key, None)


@register.filter()
def dev_config(key):
    return configuration(key=CONFIGURATION_DEV).get(key, '')


@register.filter()
def to_duration_description(package):
    if package.startswith('two_year'):
        return '2-Years Membership'
    elif package.startswith('one_year'):
        return '1-Year Membership'
    elif package.startswith('six_month'):
        return '6-Months Membership'
    elif package.startswith('three_month'):
        return '3-Months Membership'
    elif package.startswith('one_month'):
        return '1-Month Membership'
    elif package.startswith('one_day'):
        return '1-Day Membership'
    else:
        return package.replace('_', ' ')


@register.filter()
def to_package_description(package):
    product_type = product_code_to_product_type(package, None)
    _ = to_duration_description(package)
    return f"{_} {product_type.replace('_', ' ')}"


@register.filter()
def startswith(text, starts):
    return text.startswith(starts)

@register.filter()
def remove_description(string):
  """
  Removes the part of the string after the first opening parenthesis.
  """
  return string[:string.find("(")] if "(" in string else string


@register.filter()
def family_member_count(membership):
    match = re.match(r'^x(\d+):(.+)$', membership)
    if match:
        return int(match.group(1))
    return 1

@register.filter()
def random_brazil_phone_number(string=''):

    country_code = random.choice(['', '+55', '+55 '])
    area_code = str(random.randint(10, 99))
    sep = random.choice(['', ' '])
    number = '9' + ''.join(str(random.randint(0, 9)) for _ in range(8))
    return f"{country_code}{area_code}{sep}{number}"
