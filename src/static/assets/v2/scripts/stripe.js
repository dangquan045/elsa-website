'use strict';

var stripe_data = {};

// Calls stripe.confirmCardPayment
// If the card requires authentication Stripe shows a pop-up modal to
// prompt the user to enter authentication details without leaving your page.
var payWithCard = function (token, order_no, email) {
    loadingL();
    $.post(
        '/payment/purchase-stripe-onetime',
        {
            'order_no': order_no,
            'email': email,
            'card': {
                "cvc": "string",
                "exp_month": 0,
                "exp_year": 0,
                "name": "string",
                "number": 0
            },
            'id': token,
        },
        function (data, status, xhr) {
            stopLoadingL();

        }
    );
};

/* ------- UI helpers ------- */

// Show a spinner on payment submission
var loading = function (isLoading) {
    if (isLoading) {
        // Disable the button and show a spinner
        document.querySelector("button").disabled = true;
        document.querySelector("#spinner").classList.remove("hidden");
        document.querySelector("#button-text").classList.add("hidden");
    } else {
        document.querySelector("button").disabled = false;
        document.querySelector("#spinner").classList.add("hidden");
        document.querySelector("#button-text").classList.remove("hidden");
    }
};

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

    // Disable the button until we have Stripe set up on the page
    document.querySelector("button").disabled = true;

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
            stopLoadingL();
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
    );
};