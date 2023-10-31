'use strict';

function trackingError(error) {
    if (typeof window.tracking_error === 'function') {
        window.tracking_error(error)
    }
}

var membership_, checked_membership;

function paypal(_membership) {
    if (_membership) {
        membership_ = _membership;
    }
    if (!membership_) {
        membership_ = 'lifetime_membership';
    }
    $("#name_membership").text(order_description ? order_description[membership_] : membership_);
    $("#price").text(prices.discount_prices[membership_] + prices.currency.toUpperCase());
    $("#total_pay").text(prices.discount_prices[membership_] + prices.currency.toUpperCase());

    $('#apply-discount-message').text('');
    $('#apply-discount-message').hide();
}

function _getParam(p) {
    var match = RegExp('[?&]' + p + '=([^&]*)').exec(window.location.search);
    return match && decodeURIComponent(match[1].replace(/\+/g, ' '));
}

function check_paypal(is_pay, button) {
    // voucher = $('#discount-input').val();
    var voucher = '';
    // var _membership = button.attr('membership') || button.data('membership');
    // if (_membership) {
    //     membership_ = _membership;
    // }

    var price = (prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership_] : prices.discount_prices[membership_];
    var _currency = (prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency;
    loadingL();
    var crm_id = '';
    try {
        crm_id = payment.record_id ? payment.record_id : '';
    } catch (error) {
        crm_id = '';
    }
    var web_tracking_lead_source = '';
    try {
        web_tracking_lead_source = WEB_TRACKING_LEAD_SOURCE;
    } catch (error) {
        web_tracking_lead_source = payment.web_tracking_lead_source || $('input[name=web_tracking_lead_source]').val() || '';
    }
    $.post(
        '/payment/check-discount-paypal',
        {
            'crm_id': crm_id,
            'voucher': voucher,
            'currency': _currency,
            'discount_code': DISCOUNT_CODE,
            'lead_source': LEAD_SOURCE,
            'web_tracking_lead_source': web_tracking_lead_source,
            'membership': membership_,
            'price': price,
            'method': 'paypal',
            'session_token': getSessionToken()
        },
        function (data, status, xhr) {
            // alert(data);
            // button.button('reset');
            if (!is_pay) stopLoadingL();
            if (data['new_price']) {
                $('#paypal-form input[name="amount"]').val(data['new_price']);
                $('#paypal-form input[name="currency_code"]').val(_currency.toUpperCase());
                $("#total_pay").text(data['new_price'] + _currency.toUpperCase());
                $('#paypal-form input[name="item_number"]').val(`${data['discount_code']}-ELSASPEAK-${data['order_no']}`);
                $('#paypal-form input[name="custom"]').val(data['signature']);
                checked_membership = membership_;
                $('#paypal-form input[name="item_name"]').val(membership_);
            }
            if (voucher) {
                if (data['is_valid']) {
                    var message = data['is_valid'];
                    // message = message.replace('Applied', 'Áp dụng thành công!')
                    var total_amount_discount = price - data['new_price'];
                    if (total_amount_discount == 0) {
                        message = 'Sorry, the discount code does not apply for this package!'
                    }
                    $('#apply-discount-message').text(message);
                    $('#apply-discount-message').css("color", "green");
                    $('#apply-discount-message').show();
                    if ($('#apply-discount-message').length <=0)
                    {
                        showPayErrorAlert(message);
                    }
                } else {
                    let message = data['message'];
                    $('#apply-discount-message').text(message);
                    $('#apply-discount-message').css("color", "red");
                    $('#apply-discount-message').show();
                    if ($('#apply-discount-message').length <=0)
                    {
                        showPayErrorAlert(message);
                    }
                }
            }
            if (data['signature'] && data['order_no'] && data['new_price'] && data['message'] != 'Bad price') {
                checked_membership = membership_;
                if (is_pay) {
                    $("#paypal-form").submit();
                }
            }
            else
            {
                let message = data['message'];
                if ($('#apply-discount-message').length <=0 && message)
                {
                    showPayErrorAlert(message);
                    trackingError({errorMessage: 'Apply discount: ' + message});
                }
                stopLoadingL();
            }
        }
    ).fail(function (xhr, status, error) {
        stopLoadingL();
        trackingError({errorMessage: "Check discount Paypal: " + status + " " + error});
    });
}


$("document").ready(function () {
    $('#js-elsa-upgrade').on('shown.bs.modal', function () {
        if (!membership_) {
            // TODO: revise this code to get membership_, it does not work 
            membership_ = $('.item.active').data('type');
        }
        if (!membership_) {
            membership_ = $('#stripe-form input[name="item_name"]').val()
        }
    });
    $(".js-copy").on("click", function (e) {
        e.preventDefault();
        var t = $(this),
            a = $(t.attr("data-target")),
            i = document.createElement("input");
        i.style = "position: absolute; left: -1000px; top: -1000px; z-index:99999",
            i.value = a.text(),
            document.getElementById("js-elsa-upgrade").appendChild(i), i.select(),
            document.execCommand("copy"), document.getElementById("js-elsa-upgrade").removeChild(i)
    });
    var t = $("#js-elsa-plan");
    t.find(".item").on("click", function (event) {
        event.preventDefault();
        var a = $(this);
        t.find(".item.active").removeClass("active");
        $('#paypal-form input[name="os0"]').val(a.data("type"));
        a.addClass("active");
        var e = $(this).data("type");
        if (!e) {
            e = $(this).attr('data-type');
        }
        paypal(e);
    });
    $("#elsa-paypal").on("click", function () {
        check_paypal(true, $(this));
    });
    $(".btn-download").on("click", function () {
        var t = "https://itunes.apple.com/us/app/elsa-speak/id1083804886";
        "Android" === e.isMobile() && (t = "https://play.google.com/store/apps/details?id=us.nobarriers.elsa"),
            "unknown" === e.isMobile() ? $("html,body").animate({scrollTop: $(".section-mobile-app").offset().top}, "slow") : window.location.href = t
    });
    $("#discount-button").click(function () {
        $('#apply-discount-message').text('');
        $('#apply-discount-message').hide();
        check_paypal(false, $(this));
    });
    $('#submit-paypal').on('click', function (e) {
        e.preventDefault();
        if (!$('#paypal-form input[name="custom"]').val() || !$('#paypal-form input[name="item_number"]').val()) {
            check_paypal(true, $(this));
        } else if (checked_membership != membership_) { // detect membership change
            // Mar 10 2021 [BUG] (Louis): if the last check_paypal did not submit form -> user change package -> do not call check_paypal again and  submit form with wrong data
            check_paypal(true, $(this));
        } else {
            $("#paypal-form").submit();
        }
        return false;
    });
});
