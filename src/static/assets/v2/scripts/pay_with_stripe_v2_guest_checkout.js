'use strict';

function getSourceUrl() {
    console.log('getSourceUrl');
    if (window.location.pathname == '/payment/stripe/checkout') {
        return localStorage.getItem('source_url') || document.referrer;
    }
    return window.location.href;
}

function getSiteId() {
    console.log('getSiteId');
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
    console.log('trackingError');
    if (typeof window.tracking_error === 'function') {
        window.tracking_error(error)
    }
}

let STRIPE_DATA = {};
let SUBSCRIPTION_PAYMENT = {
    order_id: null,
    product_id: null,
    token: null,
};
let ONETIME_PAYMENT = {
    order_id: null,
    product_id: null,
    token: null,
};
let PAYMENT_METHOD_ID = '-1';
const reCAPTCHA_v3_site_key = '6LdKlJAfAAAAAEIWX0i-spPCQipZ7jNMW7Rk-vVh';
let reCAPTCHA_response;

function getActiveSessionV2() {
    console.log('getActiveSessionV2')
    var object = JSON.parse(localStorage.getItem("session_token"));
    if (object) {
        console.log('object', object);
        if (PAY_WITH_ACCOUNT || PAY_AS_GUEST) {
            console.log('getActiveSessionV2PAY_WITH_ACCOUNT', PAY_WITH_ACCOUNT);
            return object;
        } else {
            if ((object.profile && object.profile.type && object.profile.type === 'guest')) {
                return null;
            }
            var dateString = object.timestamp;
            var now = new Date().getTime();
            if (now - dateString < 15 * 60000) {
                return object;
            }
        }
    }
    return null;
}

function getSessionTokenV2() {
    console.log('getSessionTokenV2')
    var object = getActiveSessionV2();
    if (object && object.value) {
        return object.value;
    } else {
        return '';
    }
}

function getSessionProfileV2() {
    console.log('getSessionProfileV2')
    var object = getActiveSessionV2();
    if (object && object.profile) {
        return object.profile;
    } else {
        return '';
    }
}

function getSessionEmailOrUserIdV2() {
    console.log('getSessionEmailOrUserIdV2')
    var profile = getSessionProfileV2();
    if (profile) {
        if (profile.email) {
            return profile.email
        } else if (profile.userId) {
            return profile.userId
        }
    }
    return '';
}

function getThankYouUrl(paymentId, order_id) {
    console.log('getThankYouUrl')
    let _package = $('#stripe-form input[name="item_name"]').val();
    let amount = 0;
    let _currency = (prices.usd_require || _getParam('currency') === 'usd') ? 'USD' : prices.currency;
    let _url = ''
    // if (_package.startsWith('lifetime_membership') || _package.startsWith('two_year')) {
    if (getPackageType(_package) == 'onetime') {
        amount = prices.discount_prices[_package];
        _url = `${location.origin}/payment/thank-you/stripe?order_id=${order_id}&amount=${amount}&currency=${_currency}`
    } else {
        let is_trial = prices.trial_period_days ? (!!prices.trial_period_days[_package]) : false;
        if (is_trial) amount = prices.discount_prices[_package];
        else
            amount = prices.first_cycle_prices ? (prices.first_cycle_prices[_package] ? prices.first_cycle_prices[_package] : prices.discount_prices[_package]) : prices.discount_prices[_package];
        _url = `${location.origin}/payment/thank-you/sub_stripe?is_trial=${is_trial}&amount=${amount}&currency=${_currency}`
    }
    if (paymentId)
        return `${_url}&id=${paymentId}`;
    else
        return _url;
}

function setPaymentMethodId(id) {
    console.log('setPaymentMethodId')
    PAYMENT_METHOD_ID = id;
    if (PAYMENT_METHOD_ID === '-1') {
        $(".name, .cardbox, #email-form-group").removeClass('hide');

        $("#stripe-form .stripe-form-group #name, #stripe-form .stripe-form-group #email").prop('required', true);
        $("#stripe-form .stripe-form-group  #cvc").prop('required', false);
        $("#stripe-form .stripe-form-group ").css('opacity', '');
        $("#stripe-form .stripe-form-group input").prop('disabled', '');
    } else {
        $(".name, .cardbox, #email-form-group").addClass('hide');
        $("#stripe-form .stripe-form-group #name, #stripe-form .stripe-form-group #email").prop('required', false);
        $("#stripe-form .stripe-form-group input").prop('disabled', true);
        $("#stripe-form .stripe-form-group ").css('opacity', 0.5);
    }
}

function stripePaymentMethodHandler(result) {
    console.log('stripePaymentMethodHandler')
    console.log('stripePaymentMethodHandler', result);
    if (result.error) {
        stopLoadingL();
        unlockStripeSubmit();
        showPayErrorAlert(result.error.message);
        if (window.paymentEventsTracking) paymentEventsTracking('payment_fail', 0, '', result.error.message || ''); 
    } else {
        const membership = $('#stripe-form input[name="item_name"]').val();
        const token = result.token.id;
        const type = (PAY_WITH_ACCOUNT || PAY_AS_GUEST) ? 'guest' : 'account';
        let json = {
            "source_url": getSourceUrl(), // for tracking payment source
            "site_code": getSiteId(),
            'payment_method_id': PAYMENT_METHOD_ID,
            'token': token,
            'verify': {
                'checksum': reCAPTCHA_response,
                'version': '3',
            }
        }

        if (PAYMENT_METHOD_ID === '-1') {
            delete json.payment_method_id;
        } else {
            delete json.token;
        }

        loadingL();

        // if (membership.startsWith('lifetime_membership') || membership.startsWith('two_year')) {
        if (getPackageType(membership) == 'onetime') {
            if (prices.promo && prices.promo.onetime && prices.promo.onetime[membership] && prices.promo.onetime[membership].is_promotion_applied) {
                json['promotion_code'] =  prices.promo.code.code || ''
                json['promotion_token'] = prices.promo.onetime[membership].promotion_token
            }
            const onetime_json = Object.assign({}, json, {
                'order_id': ONETIME_PAYMENT.order_id,
                'product_id': ONETIME_PAYMENT.product_id,
                'return_url': `${location.origin}/payment/thank-you/stripe`,
            });
            const req = makeOnetimeRequest();
            console.log('onetime_json', ONETIME_PAYMENT.token);
            req.setData(type, ONETIME_PAYMENT.token, onetime_json);
            req.post();
        } else {
            if (prices.promo && prices.promo.subscription && prices.promo.subscription[membership] && prices.promo.subscription[membership].is_promotion_applied) {

                json['promotion_code'] =  prices.promo.code.code || ''
                json['promotion_token'] = prices.promo.subscription[membership].promotion_token
            }
            const sub_json = Object.assign({}, json, {
                'order_id': SUBSCRIPTION_PAYMENT.order_id,
                'product_id': SUBSCRIPTION_PAYMENT.product_id,
                'return_url': `${location.origin}/payment/thank-you/sub_stripe`,
            });

            if (!PAY_AS_GUEST) {
                sub_json.email = getSessionEmailOrEmailPaymentFormOrUserId();
            }
            
            const req = makeSubscriptionRequest()
            console.log('sub_json', SUBSCRIPTION_PAYMENT.token);
            req.setData(type, SUBSCRIPTION_PAYMENT.token, sub_json)
            req.post();
        }
    }
}

function stripeReadyHandler() {
    console.log('stripeReadyHandler')
    console.log('stripeReadyHandler');
    stripe = Stripe(stripe_pk);
    const elements = stripe.elements();
    const style = {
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

    const cardElement = elements.create("card", {style: style, hidePostalCode: true});
    // Stripe injects an iframe into the DOM
    cardElement.mount("#card-element");

    cardElement.on("change", function (event) {
        // Disable the Pay button if there are no card details in the Element
        document.querySelector("button").disabled = event.empty;
        document.querySelector("#card-error").textContent = event.error ? event.error.message : "";
    });

    const form = document.getElementById("stripe-form");

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        if(PAY_AS_GUEST) checkStripe();
        if(window.paymentEventsTracking) paymentEventsTracking('payment_click');
        grecaptcha.ready(function () {
            grecaptcha.execute(reCAPTCHA_v3_site_key, {action: 'submit'}).then(function (token) {
                reCAPTCHA_response = token;
                // need to check sessionToken here
                const sessionTokenOnPay = getSessionTokenV2(PAY_WITH_ACCOUNT);
                const emailOnPay = getSessionEmailOrUserIdV2(PAY_WITH_ACCOUNT);

                if (!sessionTokenOnPay || !emailOnPay) {
                    showLoginRequiredModal();
                } else {
                    loadingL();
                    lockStripeSubmit();
                    if (!window.PAY_WITH_ACCOUNT && !window.PAY_AS_GUEST) updateEmailBeforePayment();

                    if (PAYMENT_METHOD_ID === '-1') {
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
}

function checkStripe() {
    console.log('checkStripe')
    console.log('checkStripe');
    let _crm_id = '';
    try {
        _crm_id = payment.record_id ? payment.record_id : '';
    } catch (error) {
        _crm_id = '';
    }
    let _web_tracking_lead_source = '';
    try {
        _web_tracking_lead_source = WEB_TRACKING_LEAD_SOURCE;
    } catch (error) {
        if (!(typeof payment === 'undefined' || payment === null)) {
            _web_tracking_lead_source = payment.web_tracking_lead_source || $('input[name=web_tracking_lead_source]').val() || '';
        }
    }
    const _package = $('#stripe-form input[name="item_name"]').val();

    let email = getSessionEmailOrUserIdV2(PAY_WITH_ACCOUNT);
    let session_token = getSessionTokenV2(PAY_WITH_ACCOUNT);
    if (PAY_WITH_ACCOUNT) {
        email = USER_EMAIL;
        session_token = USER_EXTERNAL_ID;
    }
    if (PAY_AS_GUEST) {
        email = USER_EMAIL;
        session_token = USER_TOKEN;
    }

    const data = {
        crm_id: _crm_id,
        voucher: '',
        discount_code: DISCOUNT_CODE,
        lead_source: LEAD_SOURCE,
        web_tracking_lead_source: _web_tracking_lead_source,
        membership: _package,
        currency: (prices['usd_require'] || _getParam('currency') === 'usd') ? 'USD' : prices.currency,
        price: (prices['usd_require'] || _getParam('currency') === 'usd') ? prices['usd'][_package] : prices['discount_prices'][_package],
        email: email,
        session_token: session_token,
        pay_with_account: PAY_WITH_ACCOUNT,
        promo: prices.promo?.code?.code || ''
    }
console.log('data', data);
    loadingL();

    if (STRIPE_DATA && STRIPE_DATA[_package]) {
        // not call first time
        stopLoadingL();
    } else {
        // if (_package.startsWith('lifetime_membership') || _package.startsWith('two_year')) {
        if (getPackageType(_package) == 'onetime') {
            data.product_id = prices['onetime'][data.membership];
            stripeOnetimeOrder(data).then(stopLoadingL);
        } else {
            data.product_id = prices['subscription'][data.membership];
            stripeSubscriptionOrder(data).then(stopLoadingL);
        }
    }
}

async function getPayments() {
    console.log('getPayments')
    console.log('getPayments');
    // 2023-05-16: Hide card save session
    $("#payment-method-form").hide();
    setPaymentMethodId('-1');
    return;
    // no need to get payment methods with guest
    if (typeof PAY_WITH_ACCOUNT !== 'undefined') {
        setPaymentMethodId('-1');
        return;
    };

    return $.ajax({
        url: `${base_payment_url}/account/payment-methods`,
        type: "GET",
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', getSessionToken());
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (resp) {
            if (resp && resp.length > 0) {
                $("#payment-method-form").show();
                $('#payment-method-form select').empty();
                for (let idxPayment = 0; idxPayment < resp.length; idxPayment++) {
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

async function stripeOnetimeOrder(data) {
    console.log('stripeOnetimeOrder')
    console.log('stripeOnetimeOrder', data);
    try {
        await getPayments();
        const order = makeOnetimeOrder();
        order.setData(data);
        await order.createOrder();
        ONETIME_PAYMENT = order.getPayment();
    } catch (error) {
        console.log(error);
    }
}

async function stripeSubscriptionOrder(data) {
    console.log('stripeSubscriptionOrder')
    console.log('stripeSubscriptionOrder');
    try {
        await getPayments();
        const order = makeSubscriptionOrder();
        order.setData(data);
        await order.createOrder();
        SUBSCRIPTION_PAYMENT = order.getPayment();
    } catch (error) {
        console.log(error);
    }
}

function showLoginRequiredModal() {
    console.log('showLoginRequiredModal')
    $('#js-elsa-signin-required').modal('show');
    $('#js-elsa-upgrade').modal('hide');
    stopLoadingL();
}

function showUpgradeErrorModal() {
    console.log('showUpgradeErrorModal')
    $('#js-elsa-upgrade-error').modal('show');
    $('#js-elsa-upgrade').modal('hide');
    stopLoadingL();
}

function resetError() {
    console.log('resetError')
    $('#exclamation-circle').addClass('hide');
    $('#card-element').removeClass('card-element-error');
    $('#card-error').text('');
    $('#submit').attr('disabled', false);
}

function lockStripeSubmit() {
    console.log('lockStripeSubmit')
    $('#submit-stripe').attr('disabled', true);
}

function unlockStripeSubmit() {
    console.log('unlockStripeSubmit')
    $('#submit-stripe').attr('disabled', false);
}

function makeOnetimeOrder() {
    console.log('makeOnetimeOrder')
    console.log('makeOnetimeOrder');
    let order = {
        'voucher': null,
        'currency': null,
        'discount_code': DISCOUNT_CODE,
        'lead_source': LEAD_SOURCE,
        'web_tracking_lead_source': '',
        'membership': null,
        'price': null,
        'method': 'stripe',
        'session_token': null,
        'email': null,
        'promo': ''
    };

    let payment = {
        'order_id': null,
        'product_id': null,
        'token': null,
        'membership': null,
    };

    async function createOrder() {
        console.log('createOrder')
        return $.post(
            '/payment/check-discount-stripe-onetime',
            order,
            function (data, _status, _xhr) {
                if (data['order_no']) {
                    payment.order_id = data['order_no'];
                    payment.membership = order.membership;

                    if (data['user_token']) {
                        payment.token = data['user_token'];
                    } else if (PAY_AS_GUEST) {
                        payment.token = USER_TOKEN;
                    } else {
                        payment.token = order.session_token;
                    }

                    if (prices['onetime'] && (order.membership in prices['onetime'])) {
                        payment.product_id = prices['onetime'][order.membership];
                    } else {
                        // if package not exist in onetime then show error
                        showUpgradeErrorModal();
                    }
                    // save for another call
                    Object.assign(STRIPE_DATA, {
                        [order.membership]: payment.order_id
                    });
                    console.log('payment', payment);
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

    function setData(_data) {
        order = _data
    }

    function getPayment() {
        return payment;
    }

    return {
        setData,
        createOrder,
        getPayment,
    }
}

function makeOnetimeRequest() {
    console.log('makeOnetimeRequest')
    console.log('makeOnetimeRequest');
    let _url, _tokenName, _tokenValue, _json;

    function setData(type, token, json) {
        _url = `${base_payment_url}/${type}/payment`;
        _tokenName = (type === 'guest') ? 'x-user-token' : 'x-session-token';
        _tokenValue = token;
        _json = json;
    }

    function handleSuccess(data, _textStatus, _jQxhr) {
        console.log('handleSuccess')
        if (data.status === 'pending') {
            top.location.href = data.verify;
        } else if (data.id) {
            top.location.href = getThankYouUrl(data.id, _json.order_id);
        } else {
            window.location.href = getThankYouUrl(null, _json.order_id);
        }
    }

    function handleError(jqXhr, _textStatus, _errorThrown) {
        console.log('handleError')
        stopLoadingL();
        unlockStripeSubmit();
        showPayErrorAlert(jqXhr.responseJSON.detail);
        if (window.paymentEventsTracking) paymentEventsTracking('payment_fail', 0, jqXhr.responseJSON.error_code || '', jqXhr.responseJSON.detail || '');
        if (jqXhr.responseJSON.error_code && jqXhr.responseJSON.error_code === 'LIFETIME_EXISTS') {
            $('#pay-conflict-error').show();
        }
        STRIPE_DATA = {};
    }

    function post() {
        console.log('post')
        $.ajax({
            url: _url,
            dataType: 'json',
            type: 'post',
            contentType: 'application/json',
            data: JSON.stringify(_json),
            beforeSend: function (xhr) {
                console.log('beforeSend', _tokenName, _tokenValue, _json);
                xhr.setRequestHeader(_tokenName, _tokenValue);
                xhr.setRequestHeader('store', 'stripe');
            },
            success: handleSuccess,
            error: handleError
        });
    }

    return {
        setData,
        post,
    }
}

function makeSubscriptionOrder() {
    console.log('makeSubscriptionOrder')
    console.log('makeSubscriptionOrder');
    let order = {
        'crm_id': null,
        'voucher': null,
        'currency': null,
        'web_tracking_lead_source': null,
        'membership': null,
        'price': null,
        'email': null,
        'session_token': null,
        'discount_code': DISCOUNT_CODE,
        'lead_source': LEAD_SOURCE,
        'method': 'stripe',
        'promo': ''
    };

    let payment = {
        'order_id': null,
        'product_id': null,
        'token': null,
        'membership': null
    };

    async function createOrder() {
        return $.ajax({
            type: "GET",
            url: '/payment/get-stripe-sub_order',
            data: order,
            dataType: 'json',
            success: function (data) {
                payment.order_id = data.order_id;
                payment.membership = order.membership;
                if (PAY_WITH_ACCOUNT) {
                    const user_token = data.user_token || '';
                    if (user_token.length > 0) {
                        payment.token = user_token;
                    }
                } else if (PAY_AS_GUEST) {
                    payment.token = USER_TOKEN;
                } else {
                    payment.token = order.session_token;
                }

                if (prices.subscription && (order.membership in prices.subscription)) {
                    payment.product_id = prices.subscription[order.membership];
                } else {
                    // if package not exist in subscription then show error
                    showUpgradeErrorModal();
                }
                // save for another call
                Object.assign(STRIPE_DATA, {
                    [order.membership]: payment.order_id
                });
                console.log('payment', payment);
            }
        }).fail(function (_xhr, _status, _error) {
            showUpgradeErrorModal();
        });
    }

    function setData(_data) {
        order = _data
    }

    function getPayment() {
        return payment;
    }

    return {
        setData,
        createOrder,
        getPayment,
    }
}

function makeSubscriptionRequest() {
    console.log('makeSubscriptionRequest')
    console.log('makeSubscriptionRequest');
    let _url, _tokenName, _tokenValue, _json;

    function setData(type, token, json) {
        _url = `${base_payment_url}/${type}/subscription`;
        _tokenName = (type === 'guest') ? 'x-user-token' : 'x-session-token';
        _tokenValue = token;
        _json = json;
    }

    function handleSuccess(data, _textStatus, _jQxhr) {
        console.log('handleSuccess')
        if (data.verify) {
            window.location.href = data.verify;
        } else if (data.id) {
            window.location.href = getThankYouUrl(data.id, _json.order_id);
        } else {
            window.location.href = getThankYouUrl(null, _json.order_id);
        }
        stopLoadingL();
        unlockStripeSubmit();
    }

    function handleError(jqXhr, _textStatus, _errorThrown) {
        console.log('handleError')
        stopLoadingL();
        unlockStripeSubmit();
        showPayErrorAlert(jqXhr.responseJSON.detail);
        if (window.paymentEventsTracking) paymentEventsTracking('payment_fail', 0, jqXhr.responseJSON.error_code || '', jqXhr.responseJSON.detail || '');
        if (jqXhr.responseJSON.error_code && jqXhr.responseJSON.error_code === 'SUBSCRIPTION_EXISTS') {
            $('#pay-conflict-error').show();
        }
        STRIPE_DATA = {};
    }

    function post() {
        $.ajax({
            url: _url,
            dataType: 'json',
            type: 'post',
            contentType: 'application/json',
            data: JSON.stringify(_json),
            beforeSend: function (xhr) {
                console.log('beforeSend', _tokenName, _tokenValue, _json);
                xhr.setRequestHeader(_tokenName, _tokenValue);
                xhr.setRequestHeader('store', 'stripe');
            },
            success: handleSuccess,
            error: handleError
        });
    }

    return {
        setData,
        post,
    }
}

$("document").ready(function () {
    $('#js-elsa-signin-required').on('hidden.bs.modal', function () {
        console.log('hidden.bs.modal')
        showLoginModal();
    });
    $('#payment-method-form select').on('change', function () {
        console.log('change')
        setPaymentMethodId(this.value);
        resetError();
    });
});

function updateEmail(email) {
    var session = getActiveSessionV2();
    if (session && session.value) {
        var url = be_api + '/user/api/v1/account/email';
        var data = {
            email: email
        };
        $.ajax({
            url: url,
            type: 'POST',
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
    let _email = getSessionEmail();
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