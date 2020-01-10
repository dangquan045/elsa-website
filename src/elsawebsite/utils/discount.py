def bonus(price_reducing_code, membership=''):
    params = {}
    if price_reducing_code == 'SENDO1':
        bonus_vouchers = {
            '1': {
                'ma_qua_tang': 'ELSAPHIM',
                'link_ap_dung': 'https://go.sendo.vn/ELSAPHIM',
            },
            '2': {
                'ma_qua_tang': 'PHIMSENDO',
                'link_ap_dung': 'https://go.sendo.vn/PHIMSENDO',
            },
        }
        if membership in ['six_months_credit', 'three_months_credit']:
            params.update(bonus_vouchers['1'])
        elif membership in ['one_month_credit']:
            params.update(bonus_vouchers['2'])
    return params


