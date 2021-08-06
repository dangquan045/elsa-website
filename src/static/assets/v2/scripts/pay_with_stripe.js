'use strict';

var stripe_data = {};
var sub_stripe_payment = {};
var products = [];
var payment_method_id = '-1';

function stripePaymentMethodHandler(result) {
    if (result.error) {
        // Show error in payment form
        console.error(error);
    } else {
        var _package = $('#stripe-form input[name="item_name"]').val();
        var token = result.token.id;

        loadingL();

        if (_package === 'lifetime_membership') {
            onetimeStripeOrder(token, payment_method_id);
        } else {
            var json = {
                'email': getSessionEmailOrEmailPaymentFormOrUserId(),
                'order_id': sub_stripe_payment.orderId,
                'payment_method_id': payment_method_id,
                'product_id': sub_stripe_payment.productId,
                'return_url': `${location.origin}/payment/thank-you/sub_stripe`,
                'token': token
            };

            if (payment_method_id === '-1') {
                delete json.payment_method_id;
            } else {
                delete json.token;
            }

            payWithCardSubscription(getSessionToken(), json);
        }
    }
}

var initStripe = function () {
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

    var cardElement = elements.create("card", { style: style });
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

        if (payment_method_id === '-1') {
            stripe.createToken(cardElement, {
                name: $('#name').val()
            }).then(stripePaymentMethodHandler);
        } else {
            stripePaymentMethodHandler({ token: { id: 'placeholder' } })
        }

    });
};

var payWithCard = function (json) {
    $.ajax({
        url: `${base_payment_url}/account/payment`,
        dataType: 'json',
        type: 'post',
        contentType: 'application/json',
        data: JSON.stringify(json),
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', getSessionToken());
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (data, textStatus, jQxhr) {
            if (data.status === 'pending') {
                top.location.href = data.verify;
            } else if (data.id) {
                top.location.href = `/payment/thank-you/stripe?id=${data.id}&order_id=${data.order_id}`;
            } else {
                window.location.href = `/payment/thank-you/stripe`;
            }
        },
        error: function (jqXhr, textStatus, errorThrown) {
            stopLoadingL();
            showPayErrorAlert(jqXhr.responseJSON.detail);
        }
    });
};

var payWithCardSubscription = function (token, json) {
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
        success: function (data, textStatus, jQxhr) {
            if (data.verify) {
                window.location.href = data.verify
            } else if (data.id) {
                window.location.href = `/payment/thank-you/sub_stripe?id=${data.id}`;
            } else {
                window.location.href = `/payment/thank-you/sub_stripe`;
            }
            stopLoadingL();
        },
        error: function (jqXhr, textStatus, errorThrown) {
            stopLoadingL();
            showPayErrorAlert(jqXhr.responseJSON.detail);
        }
    });
};

var prepareOnetimePayWithCard = function (order_no, token) {
    var product_id = prices.onetime.lifetime_membership;
    var json = {
        'product_id': product_id,
        'order_id': order_no,
        'payment_method_id': payment_method_id,
        'return_url': `${location.origin}/payment/thank-you/stripe`,
        'token': token,
    };

    if (payment_method_id === '-1') {
        delete json.payment_method_id;
    } else {
        delete json.token;
    }

    payWithCard(json);
};

var onetimeStripeOrder = function (token) {
    var _package = $('#stripe-form input[name="item_name"]').val();
    if (stripe_data && stripe_data[_package] && stripe_data[_package]['order_no']) {
        var order_no = stripe_data[_package]['order_no'];
        prepareOnetimePayWithCard(order_no, token);
    } else {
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
        $.post(
            '/payment/check-discount-stripe-onetime',
            {
                // 'crm_id': stripe_data && stripe_data[_package] ? stripe_data[_package]['crm_id'] : _crm_id,
                'voucher': _voucher,
                'currency': _currency,
                'discount_code': DISCOUNT_CODE,
                'lead_source': LEAD_SOURCE,
                'web_tracking_lead_source': _web_tracking_lead_source,
                'membership': _package,
                'price': _price,
                'method': 'stripe',
                // 'order_no': stripe_data && stripe_data[_package] ? stripe_data[_package]['order_no'] : '',
                'session_token': getSessionToken(),
                'email': getSessionEmailOrUserId()
            },
            function (data, status, xhr) {
                if (data['order_no']) {
                    var order_no = data['order_no'];
                    var json = {
                        'order_no': order_no,
                        'crm_id': data['crm_id']
                    };
                    Object.assign(stripe_data, { [_package]: json });

                    prepareOnetimePayWithCard(order_no, token);
                } else {
                    stopLoadingL();
                    showUpgradeErrorModal();
                }
            }
        ).fail(function () {
            stopLoadingL();
            showUpgradeErrorModal();
        });
    }
};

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
            'method': 'stripe',
            'email': getSessionEmailOrUserId()
        },
        dataType: 'json',
        success: function (data) {
            callback_create_stripe_order(data, membership_)
        }
    }).fail(function () {
        showUpgradeErrorModal();
    });
};

var callback_create_stripe_order = function (data, membership) {
    sub_stripe_payment.orderId = data
};

function getProducts(membership) {
    var _membership = membership;
    if (prices.subscription && _membership in prices.subscription) {
        sub_stripe_payment.productId = prices.subscription[_membership];
    } else {
        // if package not exist in subscription then show error
        console.log(prices.subscription, _membership)
        showUpgradeErrorModal();
    }
}

// function convertMembershipToPackage(membership) {
//     if (membership == 'lifetime_membership') {
//         return 'lifetime_membership'
//     } else if (membership == 'one_year_credit') {
//         return 'one_year_membership'
//     } else if (membership == 'two_years_credit') {
//         return 'two_years_membership'
//     } else if (membership == 'six_months_credit') {
//         return 'six_months_membership'
//     } else if (membership == 'three_months_credit') {
//         return 'three_months_membership'
//     } else if (membership == 'one_month_credit') {
//         return 'one_month_membership'
//     } else if (membership == 'one_day_credit') {
//         return 'one_day_membership'
//     } else {
//         return membership;
//     }
// }

// function getMembershipByPackage(membership, products) {
//     var productSelected = {};
//     if (membership.indexOf('_credit') > 0) {
//         var package_name = membership.replace('_credit', '')
//         products.forEach(product => {
//             if (product.package.indexOf(package_name) >= 0 && product.package.indexOf('trial') < 0) {
//                 productSelected = product;
//                 return productSelected;
//             }
//         });
//     }
//     return productSelected;
// }

function getPayments() {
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
    }).fail(function () {
        showUpgradeErrorModal();
    });
}

function showUpgradeErrorModal() {
    $('#js-elsa-upgrade-error').modal('show');
    $('#js-elsa-upgrade').modal('hide');
    stopLoadingL();
}

async function onetimeStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
    try {
        await getPayments();
        stopLoadingL();
    } catch (error) {
        console.log(error);
    }
}

async function subStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price) {
    loadingL();
    try {
        await getPayments();
        await subStripeOrder(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price)
        getProducts(_package);
    } catch (error) {
        console.log(error);
    }
    stopLoadingL();
}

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
    loadingL();
    if (_package === 'lifetime_membership') {
        onetimeStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price)
    } else {
        subStripeOrderAsync(_crm_id, _voucher, _currency, _web_tracking_lead_source, _package, _price)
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

$("document").ready(function () {
    /*$(document).on('change', '.card-number', function () {
        if (!isValid(this.value)) {
            $('#exclamation-circle').removeClass('hide');
            $('#card-element').addClass('card-element-error');
            $('#card-error').text(credit_invalid_validate_msg);
            $(this).css('color', 'red');
            $('#submit').attr('disabled', true);
        } else {
            resetError();
            $(this).css('color', '#495057');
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
    });*/

    /*$(document).on('change', '.card-cvc', function () {
        var number = $('.card-number').val();
        if (!isSecurityCodeValid(number, this.value)) {
            $('#exclamation-circle').removeClass('hide');
            $('#card-element').addClass('card-element-error');
            $(this).css('color', 'red');
            $('#card-error').text(cvc_invalid_validate_msg);
            $('#submit').attr('disabled', true);
        } else {
            resetError();
            $(this).css('color', '#495057');
        }
    });*/

    /*$(document).on('change', '.card-month, .card-year', function () {
        var month = $('.card-month').val();
        var year = $('.card-year').val();
        if (month.length > 0 && year.length > 0 && !isExpirationDateValid(month, year)) {
            $('#exclamation-circle').removeClass('hide');
            $('#card-element').addClass('card-element-error');
            $(this).css('color', 'red');
            $('#card-error').text(card_expired_validate_msg);
            $('#submit').attr('disabled', true);
        } else {
            resetError();
            $(this).css('color', '#495057');
        }
    });*/

    /*$('#stripe-form').on('submit', function (event) {
        event.preventDefault();
        var _package = $('#stripe-form input[name="item_name"]').val();
        var cvc = $('#cvc').val();
        var card = {
            "cvc": cvc,
            "exp_month": $('#month').val(),
            "exp_year": $('#year').val(),
            "name": $('#name').val(),
            "number": Number($('#card_number').val().replace(/ /g, ''))
        };
        if (cvc === 0) delete card.cvc;

        loadingL();

        if (_package === 'lifetime_membership') {
            onetimeStripeOrder(card, payment_method_id);
        } else {
            var json = {
                'email': getSessionEmailOrEmailPaymentFormOrUserId(),
                'card': card,
                'order_id': sub_stripe_payment.orderId,
                'payment_method_id': payment_method_id,
                'product_id': sub_stripe_payment.productId,
                'return_url': `${location.origin}/payment/thank-you/sub_stripe`
            };
            var token = getSessionToken();
            if (payment_method_id == '-1') {
                delete json['payment_method_id'];
            } else {
                delete json.card;
            }
            payWithCardSubscription(token, json);
        }
    });*/

    $('#payment-method-form select').on('change', function () {
        setPaymentMethodId(this.value);
        resetError();
    });

    initStripe();
});
