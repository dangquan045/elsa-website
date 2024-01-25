'use strict';

function getSourceUrl() {
    if (window.location.pathname == '/payment/stripe/checkout') {
        return localStorage.getItem('source_url') || document.referrer;
    }
    return window.location.href;
}
function getSiteId() {
    try {
        if (window.pageId ) return window.pageId;
        var object = JSON.parse(localStorage.getItem("session_token"));
        if (object && object.page && object.page.pageId) {
            return object.page.pageId;
        }
        let url = getSourceUrl().split('?')[0];
        let parts = url.split('/');
        if (parts[parts.length - 1] == '') return parts[parts.length - 2];
        else return parts[parts.length - 1]
    } catch (e) {
        trackingError({errorMessage: e.message});
    }
    
}

function trackingError(error) {
    if (typeof window.tracking_error === 'function') {
        window.tracking_error(error)
    }
}

var stripe_data = {};
var sub_stripe_payment = {};
var products = [];
var payment_method_id = '-1';
var sessionTokenOnPay = '';
var emailOnPay = '';
var reCAPTCHA_v3_site_key = '6LdKlJAfAAAAAEIWX0i-spPCQipZ7jNMW7Rk-vVh';
var reCAPTCHA_response;

function getReturnUrl() {
    var _package = $('#stripe-form input[name="item_name"]').val();
    // TODO: var _package_type = $('#stripe-form input[name="item_type"]').val();
    // if (_package.startsWith('lifetime_membership') || _package.startsWith('two_year')) {
    if (getPackageType(_package) == 'onetime') {
        return `${location.origin}/payment/thank-you/stripe`;
    } else {
        return `${location.origin}/payment/thank-you/sub_stripe`;
    }
}

function getThankYouUrl(paymentId, order_id) {
    var _package = $('#stripe-form input[name="item_name"]').val();
    var amount = 0;
    var _currency = (prices.usd_require || _getParam('currency') === 'usd') ? 'USD' : prices.currency;
    var { utm_source, utm_campaign, utm_term } = getQueryString();
    var campaign = ''
    if (utm_source && utm_campaign && utm_term) {
        campaign = `&utm_source=${utm_source}&utm_campaign=${utm_campaign}&utm_term=${utm_term}`
    }
    var _url = ''
    // if (_package.startsWith('lifetime_membership') || _package.startsWith('two_year')) {
    if (getPackageType(_package) == 'onetime') {
        amount = prices.discount_prices[_package];
        _url = `${location.origin}/payment/thank-you/stripe?order_id=${order_id}&amount=${amount}&currency=${_currency}${campaign}`;
    } else {
        var is_trial = prices.trial_period_days ? (!!prices.trial_period_days[_package]) : false;
        if (is_trial) {
            amount = prices.discount_prices[_package];
        } else {
            amount = prices.first_cycle_prices ? (prices.first_cycle_prices[_package] ? prices.first_cycle_prices[_package] : prices.discount_prices[_package]) : prices.discount_prices[_package];
        }
        _url = `${location.origin}/payment/thank-you/sub_stripe?is_trial=${is_trial}&amount=${amount}&currency=${_currency}${campaign}`
    }
    if (paymentId) {
        return `${_url}&id=${paymentId}`;
    } else {
        return _url;
    }
}

// call after pay stripe
function stripePaymentMethodHandler(result) {
    if (result.error) {
        stopLoadingL();
        unlockStripeSubmit();
        showPayErrorAlert(result.error.message);
        if (window.paymentEventsTracking) paymentEventsTracking('payment_fail', 0, '', result.error.message || '');  
    } else {
        var _package = $('#stripe-form input[name="item_name"]').val();
        var token = result.token.id;

        loadingL();

        // if (_package.startsWith('lifetime_membership') || _package.startsWith('two_year')) {
        if (getPackageType(_package) == 'onetime') {
            onetimeStripeOrder(token);
        } else {
            var json = {
                "source_url": getSourceUrl(), // for tracking payment source
                "site_code": getSiteId(),
                'email': getSessionEmailOrEmailPaymentFormOrUserId(),
                'order_id': sub_stripe_payment.orderId,
                'payment_method_id': payment_method_id,
                'product_id': sub_stripe_payment.productId,
                'return_url': getReturnUrl(),
                'token': token,
                'verify': {
                    'checksum': reCAPTCHA_response,
                    'version': '3',
                }
            };
            if (prices.promo && prices.promo.subscription && prices.promo.subscription[_package] && prices.promo.subscription[_package].is_promotion_applied) {
                json['promotion_code'] =  prices.promo.code.code || ''
                json['promotion_token'] = prices.promo.subscription[_package].promotion_token
            }
            if (payment_method_id === '-1') {
                delete json.payment_method_id;
            } else {
                delete json.token;
            }

            payWithCardSubscription(sessionTokenOnPay, json);
        }
    }
}

var stripeReadyHandler = function () {
    stripe = Stripe(stripe_pk);
    var elements = stripe.elements();
    var style = {
        base: {
            color: "#495057",
            fontFamily: "Source Sans Pro,-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica Neue,Arial,sans-serif",
            fontSmoothing: "antialiased",
            fontSize: '1rem',
            "::placeholder": {
                color: "#687582"
            },
            fontWeight: 400,
        },
        invalid: {
            fontFamily: "Source Sans Pro,-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica Neue,Arial,sans-serif",
            color: "#dc3545",
            iconColor: "#dc3545"
        },

    };

    var cardElement = elements.create("card", {style: style, hidePostalCode: true});
    // Stripe injects an iframe into the DOM
    cardElement.mount("#card-element");

    cardElement.on("change", function (event) {
        // Disable the Pay button if there are no card details in the Element
        document.querySelector("button").disabled = event.empty;
        document.querySelector("#card-error").textContent = event.error ? event.error.message : "";
    });

    var form = document.getElementById("stripe-form");

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        if(window.paymentEventsTracking) paymentEventsTracking('payment_click');
        grecaptcha.ready(function () {
            grecaptcha.execute(reCAPTCHA_v3_site_key, {action: 'submit'}).then(function (token) {
                reCAPTCHA_response = token;
                // need to check sessionToken here
                sessionTokenOnPay = getSessionToken();
                emailOnPay = getSessionEmailOrUserId();
                if (!sessionTokenOnPay || !emailOnPay) {
                    showSigninRequiredModal();
                } else {
                    loadingL();
                    lockStripeSubmit();
                    if (!window.PAY_WITH_ACCOUNT) updateEmailBeforePayment();
                    if (payment_method_id === '-1') {
                        stripe.createToken(cardElement, {
                            name: $('#name').val()
                        }).then(stripePaymentMethodHandler);
                    } else {
                        stripePaymentMethodHandler({token: {id: 'placeholder'}})
                    }
                }
            });
        });
    });
};

// call after pay stripe
var payWithCard = function (json) {
    if (!sessionTokenOnPay) {
        try {
            if (typeof window.sentryLogMessage === 'function') {
                window.sentryLogMessage('Missing token on payment', {...json, ...getActiveSession()})
            }
        } catch (error) {}
        return showSigninRequiredModal();
    }

    $.ajax({
        url: `${base_payment_url}/account/payment`,
        dataType: 'json',
        type: 'post',
        contentType: 'application/json',
        data: JSON.stringify(json),
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', sessionTokenOnPay);
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (data, _textStatus, _jQxhr) {
            // trackPayment();
            if (data.status === 'pending') {
                top.location.href = data.verify;
            } else if (data.id) {
                top.location.href = getThankYouUrl(data.id, json.order_id);
            } else {
                window.location.href = getThankYouUrl(null, json.order_id);
            }
        },
        error: function (jqXhr, _status, _error) {
            stopLoadingL();
            unlockStripeSubmit();
            showPayErrorAlert(jqXhr.responseJSON.detail);
            if (window.paymentEventsTracking) paymentEventsTracking('payment_fail', 0, jqXhr.responseJSON.error_code || '', jqXhr.responseJSON.detail || '');
            if (jqXhr.responseJSON.error_code && jqXhr.responseJSON.error_code === 'LIFETIME_EXISTS') {
                $('#pay-conflict-error').show();
            }
        }
    });
};

var payWithCardSubscription = function (token, json) {
    if (!token) {
        try {
            if (typeof window.sentryLogMessage === 'function') {
                window.sentryLogMessage('Missing token on payment', {...json, ...getActiveSession()})
            }
        } catch (error) {}
        
        return showSigninRequiredModal();
    }
    $.ajax({
        url: `${base_payment_url}/account/subscription`,
        dataType: 'json',
        type: 'post',
        contentType: 'application/json',
        data: JSON.stringify(json),
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', token);
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (data, _textStatus, _jQxhr) {
            // trackPayment();
            if (data.verify) {
                window.location.href = data.verify
            } else if (data.id) {
                window.location.href = getThankYouUrl(data.id, json.order_id);
            } else {
                window.location.href = getThankYouUrl(null, json.order_id);
            }
            stopLoadingL();
            unlockStripeSubmit();
        },
        error: function (jqXhr, _textStatus, _errorThrown) {
            stopLoadingL();
            unlockStripeSubmit();
            showPayErrorAlert(jqXhr.responseJSON.detail);
            if (window.paymentEventsTracking) paymentEventsTracking('payment_fail', 0, jqXhr.responseJSON.error_code || '', jqXhr.responseJSON.detail || '');
            if (jqXhr.responseJSON.error_code && jqXhr.responseJSON.error_code === 'SUBSCRIPTION_EXISTS') {
                $('#pay-conflict-error').show();
            }
        }
    });
};

// call after pay stripe
var prepareOnetimePayWithCard = function (order_no, token, product_id=null) {
    if (product_id === null) throw new Error('Missing product id')
    var json = {
        "source_url": getSourceUrl(), // for tracking payment source
        "site_code": getSiteId(),
        'product_id': product_id,
        'order_id': order_no,
        'payment_method_id': payment_method_id,
        'return_url': getReturnUrl(),
        'token': token,
        'verify': {
            'checksum': reCAPTCHA_response,
            'version': '3',
        }
    };

    if (payment_method_id === '-1') {
        delete json.payment_method_id;
    } else {
        delete json.token;
    }
    var _package = $('#stripe-form input[name="item_name"]').val();
    if (prices.promo && prices.promo.onetime && prices.promo.onetime[_package] && prices.promo.onetime[_package].is_promotion_applied) {
        json['promotion_code'] =  prices.promo.code.code || ''
        json['promotion_token'] = prices.promo.onetime[_package].promotion_token
    }
    payWithCard(json);
};

// call after pay stripe
var onetimeStripeOrder = function (token) {
    var _package = $('#stripe-form input[name="item_name"]').val();
    if (stripe_data && stripe_data[_package] && stripe_data[_package]['order_no']) {
        var order_no = stripe_data[_package]['order_no'];
        prepareOnetimePayWithCard(order_no, token, getOnetimePackageProductId(_package));
    } else {
        var _voucher = '';
        var _price = (prices.usd_require || _getParam('currency') === 'usd') ? prices.usd[_package] : prices.discount_prices[_package];
        var _currency = (prices.usd_require || _getParam('currency') === 'usd') ? 'USD' : prices.currency;
        var _web_tracking_lead_source = '';
        try {
            _web_tracking_lead_source = WEB_TRACKING_LEAD_SOURCE;
        } catch (error) {
            if (!(typeof payment === 'undefined' || payment === null)) {
                _web_tracking_lead_source = payment.web_tracking_lead_source || $('input[name=web_tracking_lead_source]').val() || '';
            }
        }
        $.post(
            '/payment/check-discount-stripe-onetime',
            {
                'voucher': _voucher,
                'currency': _currency,
                'discount_code': DISCOUNT_CODE,
                'lead_source': LEAD_SOURCE,
                'web_tracking_lead_source': _web_tracking_lead_source,
                'membership': _package,
                'price': _price,
                'method': 'stripe',
                'session_token': sessionTokenOnPay,
                'email': emailOnPay,
                'promo': prices.promo?.code?.code || '',
                'product_id': prices['onetime'][_package]
            },
            function (data, _status, _xhr) {
                if (data['order_no']) {
                    var order_no = data['order_no'];
                    var json = {
                        'order_no': order_no,
                        'crm_id': data['crm_id']
                    };
                    Object.assign(stripe_data, {[_package]: json});

                    prepareOnetimePayWithCard(order_no, token, getOnetimePackageProductId(_package));
                } else {
                    stopLoadingL();
                    unlockStripeSubmit();
                    showUpgradeErrorModal();
                }
            }
        ).fail(function (_xhr, _status, _error) {
            stopLoadingL();
            unlockStripeSubmit();
            showUpgradeErrorModal();
        });
    }
};

// call after login/signup success
var subStripeOrder = function (_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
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
            'membership': _package,
            'price': _price,
            'method': 'stripe',
            'email': getSessionEmailOrUserId(),
            'promo': prices.promo?.code?.code || '',
            'product_id': prices['subscription'][_package]
        },
        dataType: 'json',
        success: function (data) {
            callback_create_stripe_order(data)
        }
    }).fail(function (_xhr, _status, _error) {
        showUpgradeErrorModal();
    });
};

var callback_create_stripe_order = function (data) {
    sub_stripe_payment.orderId = data.order_id;
};

// call on login/signup success
function getProducts(membership) {
    var _membership = membership;
    if (prices.subscription && _membership in prices.subscription) {
        sub_stripe_payment.productId = prices.subscription[_membership];
    } else {
        // if package not exist in subscription then show error
        // console.log(prices.subscription, _membership);
        showUpgradeErrorModal();
        trackingError({errorMessage: "Package does not exist in subscription: " + _membership});
    }
}

// call on login/signup success
function getPayments() {
    // 2023-05-16: Hide card save session
    $("#payment-method-form").hide();
    setPaymentMethodId('-1');
    return;
    var url_payment = `${base_payment_url}/account/payment-methods`;
    return $.ajax({
        url: url_payment,
        type: "GET",
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', getSessionToken());
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (resp) {
            if (resp && resp.length > 0) {
                $("#payment-method-form").show();
                $('#payment-method-form select').empty();
                for (var idxPayment = 0; idxPayment < resp.length; idxPayment++) {
                    $("#payment-method-form select").append(new Option(`${resp[idxPayment].name} - ${resp[idxPayment].last4}`, resp[idxPayment].id));
                }
                $("#payment-method-form select").append(new Option(add_credit_or_debit_msg, '-1'));
                $("#payment-method-form select").val(resp[0].id).change();
            } else {
                $("#payment-method-form").hide();
                setPaymentMethodId('-1');
            }
        },
    }).fail(function (_xhr, _status, _error) {
        showUpgradeErrorModal();
    });
}

function showSigninRequiredModal() {
    var eleSignup = document.getElementById('js-elsa-signup');
    if (eleSignup === null) {
        // redirect if don't have signup/login modal
        window.location.href = '/en/product';
    }

    $('#js-elsa-signin-required').modal('show');
    $('#js-elsa-upgrade').modal('hide');
    stopLoadingL();
}

function showUpgradeErrorModal() {
    $('#js-elsa-upgrade-error').modal('show');
    $('#js-elsa-upgrade').modal('hide');
    stopLoadingL();
}

// call on login/signup success
async function onetimeStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
    try {
        await getPayments();
        stopLoadingL();
    } catch (error) {
        console.log(error);
    }
}

// call on login/signup success
async function subStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
    loadingL();
    try {
        await getPayments();
        await subStripeOrder(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price);
        getProducts(_package);
    } catch (error) {
        console.log(error);
    }
    stopLoadingL();
}

// call on login/signup success
var checkStripe = function () {
    var _package = $('#stripe-form input[name="item_name"]').val();
    var _voucher = '';
    var _price = (prices.usd_require || _getParam('currency') === 'usd') ? prices.usd[_package] : prices.discount_prices[_package];
    var _currency = (prices.usd_require || _getParam('currency') === 'usd') ? 'USD' : prices.currency;
    var _crm_id = '';
    try {
        _crm_id = payment.record_id ? payment.record_id : '';
    } catch (error) {
        _crm_id = '';
    }
    var _web_tracking_lead_source = '';
    try {
        _web_tracking_lead_source = WEB_TRACKING_LEAD_SOURCE;
    } catch (error) {
        if (!(typeof payment === 'undefined' || payment === null)) {
            _web_tracking_lead_source = payment.web_tracking_lead_source || $('input[name=web_tracking_lead_source]').val() || '';
        }
    }
    // double check session expired
    sessionTokenOnPay = getSessionToken();
    emailOnPay = getSessionEmailOrUserId();
    if (!sessionTokenOnPay || !emailOnPay) {
        showSigninRequiredModal();
    } else {
        loadingL();
        // if (_package.startsWith('lifetime_membership') || _package.startsWith('two_year')) {
        if (getPackageType(_package) == 'onetime') {
            onetimeStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price);
        } else {
            subStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price);
        }
    }
};

function setPaymentMethodId(id) {
    payment_method_id = id;
    if (payment_method_id === '-1') {
        $(".name, .cardbox, #email-form-group").removeClass('hide');

        $("#stripe-form .stripe-form-group  #name,#stripe-form .stripe-form-group  #email").prop('required', true);
        $("#stripe-form .stripe-form-group  #cvc").prop('required', false);
        $("#stripe-form .stripe-form-group ").css('opacity', '');
        $("#stripe-form .stripe-form-group input").prop('disabled', '');
    } else {
        $(".name, .cardbox, #email-form-group").addClass('hide');
        $("#stripe-form .stripe-form-group  #name,#stripe-form .stripe-form-group  #email").prop('required', false);
        $("#stripe-form .stripe-form-group input").prop('disabled', true);
        $("#stripe-form .stripe-form-group ").css('opacity', 0.5);
    }
}

function resetError() {
    $('#exclamation-circle').addClass('hide');
    $('#card-element').removeClass('card-element-error');
    $('#card-error').text('');
    $('#submit').attr('disabled', false);
}

function lockStripeSubmit() {
    $('#submit-stripe').attr('disabled', true);
}

function unlockStripeSubmit() {
    $('#submit-stripe').attr('disabled', false);
}

$("document").ready(function () {
    $('#js-elsa-signin-required').on('hidden.bs.modal', function () {
        showLoginModal();
    });
    $('#payment-method-form select').on('change', function () {
        setPaymentMethodId(this.value);
        resetError();
    });
});

//function to update email when email input field focus is out and email is not empty and email is not equal to current email the curl will be curl -X PATCH "$URL/api/v1/account" -H "accept: application/json" -H "x-session-token: $SESSION" -H "Content-Type: application/json" -d "{\"email\":\"SangmmmmX+s$TS@elsanow.io\"}"[2:51 PM] export URL='https://staging.elsanow.co/user'
function updateEmail(email) {
    var session = getActiveSession();
    if (session && session.value) {
        var url = be_api + '/user/api/v1/account';
        var data = {
            email: email
        };
        $.ajax({
            url: url,
            type: 'PATCH',
            headers: {
                'x-session-token': session.value
            },
            data: JSON.stringify(data),
            contentType: 'application/json',
            success: function (data) {
                console.log(data);
            },
            error: function (error) {
                console.log(error);
            }
        });
    }
}

//function to validate email
function validateEmail(email) {
    var re = /\S+@\S+\.\S+/;
    return re.test(email);
}

function updateEmailBeforePayment() {
    let _email;
    let _profile = getSessionProfileV2();
    if (_profile && _profile.email) {
        _email = _profile.email;
    }
    let input_email = $('#email').val();
    if (_email && input_email == _email) return; // email does not change, do nothing
    if (input_email && validateEmail(input_email)) {
        updateEmail(input_email);
        $('#submit-stripe').attr('disabled', false);
    }
    else {
        $('#submit-stripe').attr('disabled', true);
        //append error message if email is not in correct format to input element
        $('#email').addClass('error');
        $('#email').attr('placeholder', 'Please enter a valid email');
        //append css through jquery to input element
        $('#email').css('border', '1px solid red');
    }
    
}