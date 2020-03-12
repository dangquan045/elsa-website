def two_decimal_number(num):
    if type(num) is str and ',' in num:
        num = num.replace(',', '')
    return f'{float(num):.2f}'


if __name__ == "__main__":
    print(two_decimal_number('9'))
    print(two_decimal_number('9,087'))
