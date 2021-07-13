'use strict';

var stripe_data = {};

var payWithCard = function (token) {
    var cvc = Number($('#cvc').val());
    var json = {
        'email': $('#email').val(),
        'card': {
            "cvc": cvc,
            "exp_month": $('#month').val(),
            "exp_year": $('#year').val().substr(-2),
            "name": $('#name').val(),
            "number": Number($('#card_number').val().replace(/ /g, ''))
        },
        'id': token,
    };
    if (cvc === 0) delete json.card.cvc;
    $.ajax({
        url: 'https://payment-stag.elsanow.co/payments/payment',
        dataType: 'json',
        type: 'post',
        contentType: 'application/json',
        data: JSON.stringify(json),
        success: function (data, textStatus, jQxhr) {
            stopLoadingL();
            // TODO: handle payment status
        },
        error: function (jqXhr, textStatus, errorThrown) {
            stopLoadingL();
            // TODO: show friendly error
            console.log(errorThrown);
        }
    });
};

/* ------- UI helpers ------- */

var checkStripe = function () {
    var _package = $('#stripe-form input[name="item_name"]').val();
    var _voucher = '';
    var _price = (prices.usd_require || _getParam('currency') === 'usd') ? prices.usd[_package] : prices.discount_prices[_package];
    var _currency = (prices.usd_require || _getParam('currency') === 'usd') ? 'USD' : prices.currency;
    var _crm_id = '';
    try {
        _crm_id = payment.record_id;
    } catch (error) {
        _crm_id = '';
    }
    var _web_tracking_lead_source = '';
    try {
        _web_tracking_lead_source = WEB_TRACKING_LEAD_SOURCE;
    } catch (error) {
        _web_tracking_lead_source = payment.web_tracking_lead_source || $('input[name=web_tracking_lead_source]').val() || '';
    }

    loadingL();

    $.post(
        '/payment/check-discount-stripe-onetime',
        {
            'crm_id': stripe_data && stripe_data[_package] ? stripe_data[_package]['crm_id'] : _crm_id,
            'voucher': _voucher,
            'currency': _currency,
            'discount_code': DISCOUNT_CODE,
            'lead_source': LEAD_SOURCE,
            'web_tracking_lead_source': _web_tracking_lead_source,
            'membership': _package,
            'price': _price,
            'method': 'stripe',
            'order_no': stripe_data && stripe_data[_package] ? stripe_data[_package]['order_no'] : '',
        },
        function (data, status, xhr) {
            if (data['token']) {
                var json = {
                    'token': data['token'],
                    'order_no': data['order_no'],
                    'crm_id': data['crm_id']
                };
                Object.assign(stripe_data, {[_package]: json});

                $('#stripe-form input[name="order_no"]').val(data['order_no']);

                showModal();
            }
        }
    ).done(function () {
        stopLoadingL();
    }).fail(function () {
        alert("error");
        // TODO: show friendly error popup
    });
};

$("document").ready(function () {
    $('.card-number').change(function () {
        if (!isValid(this.value)) {
            $('#card-error').text('Credit card is invalid!');
        } else {
            $('#card-error').text('');
        }
        var card = getCreditCardNameByNumber(this.value);
        if (card === 'Visa') {
            $('.card-icon').html('<i class="fa fa-cc-visa"></i>')
        } else if (card === 'Mastercard') {
            $('.card-icon').html('<i class="fa fa-cc-mastercard"></i>')
        } else if (card === 'Discover') {
            $('.card-icon').html('<i class="fa fa-cc-discover"></i>')
        } else if (card === 'Amex') {
            $('.card-icon').html('<i class="fa fa-cc-amex"></i>')
        } else if (card === 'Mastercard') {
            $('.card-icon').html('<i class="fa fa-cc-mastercard"></i>')
        } else {
            $('#card-icon').text('<i class="fa fa-credit-card"></i>');
        }
    });

    $('.card-cvc').change(function () {
        var number = $('.card-number').val();
        if (!isSecurityCodeValid(number, this.value)) {
            $('#card-error').text('CVC is invalid!');
        } else {
            $('#card-error').text('');
        }
    });

    $('.card-month, .card-year').change(function () {
        var month = $('.card-month').val();
        var year = $('.card-year').val();
        if (month.length > 0 && year.length > 0 && !isExpirationDateValid(month, year)) {
            $('#card-error').text('Card Expired!');
        } else {
            $('#card-error').text('');
        }
    });

    $('#stripe-form').on('submit', function (event) {
        event.preventDefault();
        var _package = $('#stripe-form input[name="item_name"]').val();
        loadingL();
        $.post(
            '/payment/check-discount-stripe-onetime',
            {
                'crm_id': stripe_data[_package]['crm_id'],
                'order_no': stripe_data[_package]['order_no'],
                'email': $('#email').val(),
                'name': $('#name').val(),
            },
            function (data, status, xhr) {
                if (data['token']) {
                    payWithCard(data['token']);
                }
            }
        );
    });

});