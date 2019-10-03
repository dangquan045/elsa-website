from django import template
from django.template.defaultfilters import stringfilter

register = template.Library()

@register.filter
@stringfilter
def convert_original_price(value, country):
	if country == 'IN' and value == '$29.99':
		return "INR 2199"
	elif country == 'IN' and value == '$399.99':
		return "INR 28500"
	return value

@register.filter
@stringfilter
def convert_discount_price(value, country):
	if country == 'IN' and value == '$23.99':
		return "INR 1699"
	elif country == 'IN' and value == '$79.99':
		return "INR 5699"
	return value
