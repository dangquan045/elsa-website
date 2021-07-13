'use strict';

var stripe_data = {};
var sub_stripe_payment = {}
var products = []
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
            if(data.status=='pending')
                top.location.href = data.verify;
            else
                top.location.href = '/new-payment/thank-you/stripe';
        },
        error: function (jqXhr, textStatus, errorThrown) {
            stopLoadingL();
            $('#pay-error').show();
            $('#pay-error').text(jqXhr.responseJSON.detail);
            setTimeout(function() { $("#pay-error").fadeOut(1500); }, 4000);
        }
    });
};

/* ------- UI helpers ------- */
var onetimeStripeOrder = function (_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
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
                Object.assign(stripe_data, { [_package]: json });

                $('#stripe-form input[name="order_no"]').val(data['order_no']);
            }
        }
    ).done(function () {
        stopLoadingL();
    }).fail(function () {
        $('#js-elsa-upgrade-error').modal('show');
    });
}
var subStripeOrder = function (_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
    var membership_ = _package;
    return $.ajax({
        type: "GET",
        url: '/payment/get-stripe-sub_order',
        data: {
            'crm_id': _crm_id,
            'voucher': _voucher,
            'currency': _currency,
            'discount_code': DISCOUNT_CODE,
            'lead_source': LEAD_SOURCE,
            'web_tracking_lead_source': _web_tracking_lead_source,
            'membership': membership_,
            'price': _price,
            'method': 'paypal'
        },
        dataType: 'json',
        success: function (data) {
            callback_create_stripe_order(data, membership_)
        }
    }).fail(function () {
        console.log("error");
    });
}

var callback_create_stripe_order = function (data, membership) {
    sub_stripe_payment.orderId = data
}

function getProducts(membership) {
    var url_products = 'https://payment-stag.elsanow.co/payments/products?type=' + type_product + '&codes=' + DISCOUNT_CODE;
    return $.get(
        url_products,
        function (data) {
            products = data;
            var product = data.find(x => x.package === convertMembershipToPackage(membership));
            sub_stripe_payment.productId = product.id
        }
    ).fail(function () {
        console.log("error");
    });
}

function convertMembershipToPackage(membership) {
    if (membership === 'one_year_credit') {
        return 'one_year_membership'
    }
    else {
        return '';
    }
}

function getPayments() {
    var url_payment = 'https://payment-stag.elsanow.co/account/payments';
    var token = 'OGHo/O0SG/hLYs0TXTitMLs1mqKKU4e/Sk9oNoJjSB4Q0C7YKgnWTZCbMy51Tl4hbLN4HNyYwgrMR0831YrHr8srHNFD/CzvE7AgZJpdj9UDGGK1EtqHe5uY7PaMwxNr0dSK8gYadmIlEKPjAtEYC87bmUtV60fRynVN8VnPxUQM5yI8r8OoujvRXgFbV6w+0rf9AIIsOX+AfZetOslGtw==';
    return $.ajax({
        url: url_payment,
        type: "GET",
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', token);
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (resp) {
        },
    }).fail(function () {
        alert("error");

    });
}
async function subStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
    loadingL();
    try {
        let resp = await getProducts(_package);
        resp = await getPayments();
        resp = await subStripeOrder(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price)
    }
    catch (error) {
        console.log(error)
    }
    stopLoadingL();
}

var checkStripe = function () {
    var _package = $('#stripe-form input[name="item_name"]').val();
    console.log(_package)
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
    if (_package === 'lifetime_membership') {
        onetimeStripeOrder(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price)
    } else {
        subStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price)
    }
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
        var _card_number = $('#stripe-form input[name="card_number"]').val();
        var _month = $('#stripe-form input[name="month"]').val();
        var _year = $('#stripe-form input[name="year"]').val();
        var _cvc = $('#stripe-form input[name="cvc"]').val();
        loadingL();
        if (_package === 'lifetime_membership') {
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
        } else {
            console.log(sub_stripe_payment)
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
                'order_id': sub_stripe_payment.orderId,
                'payment_method_id': sub_stripe_payment.paymentId,
                'product_id': sub_stripe_payment.productId,
                'return_url': `${location.origin}/payment/notify_stripe_subscription`
            };
            if (cvc === 0) delete json.card.cvc;
            var token = getSessionToken();
            $.ajax({
                url: 'https://payment-stag.elsanow.co/account/subscription',
                dataType: 'json',
                type: 'post',
                contentType: 'application/json',
                data: JSON.stringify(json),
                beforeSend: function (xhr) {
                    xhr.setRequestHeader('x-session-token', token);
                    xhr.setRequestHeader('store', 'stripe');
                },
                success: function (data, textStatus, jQxhr) {
                    console.log(data);
                    if (data.verify) {
                        window.location.href = data.verify
                    } else {
                        window.location.href = '/payment/notify_stripe_subscription';
                    }
                    stopLoadingL();
                    // TODO: handle payment status
                },
                error: function (jqXhr, textStatus, errorThrown) {
                    stopLoadingL();
                    // TODO: show friendly error
                    console.log(errorThrown);
                }
            });
        }


    });

});
