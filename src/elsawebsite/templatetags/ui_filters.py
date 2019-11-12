from django import template
from django.template.defaultfilters import stringfilter

register = template.Library()

ORIGINAL_PRICE_MAP = {
	'IN': {
		'$29.99': 'INR 20,00',
		'$399.99': 'INR 28,500'
	},
	'TH': {
		'$494.99': '฿ 14,989',
		'$74.99': '฿ 2,973'
	}
}

DISCOUNT_PRICE_MAP = {
	'IN': {
		'$23.99': 'INR 1,599',
		'$79.99': 'INR 5,699'
	},
	'TH': {
		'$98.99': '฿ 2,973',
		'$59.99': '฿ 1,439'
	}
}
CUSTOM_COUNTRY_LIST = ['IN', 'TH']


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
