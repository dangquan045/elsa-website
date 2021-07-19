"use strict";
var membership_, checked_membership;
var type_product = 'subscription';
var products;

function paypal(_membership) {
    console.log('xxx: ' + _membership)
    membership_ = _membership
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
    var price = (prices.usd_require || _getParam('currency') == 'usd') ? prices.usd[membership_] : prices.discount_prices[membership_];
    var _currency = (prices.usd_require || _getParam('currency') == 'usd') ? 'USD' : prices.currency;
    loadingL();
    var crm_id = '';
    try {
        crm_id = payment.record_id;
    } catch (error) {
        crm_id = '';
    }
    var web_tracking_lead_source = '';
    try {
        web_tracking_lead_source = WEB_TRACKING_LEAD_SOURCE;
    } catch (error) {
        web_tracking_lead_source = payment.web_tracking_lead_source || $('input[name=web_tracking_lead_source]').val() || '';
    }
    $.ajax({
        type: "GET",
        url: '/payment/get-stripe-sub_order',
        data: {
            'crm_id': crm_id,
            'voucher': voucher,
            'currency': _currency,
            'discount_code': DISCOUNT_CODE,
            'lead_source': LEAD_SOURCE,
            'web_tracking_lead_source': web_tracking_lead_source,
            'membership': membership_,
            'price': price,
            'method': 'paypal'
        },
        dataType: 'json',
        success: function (data) {
            callback_create_stripe_order(data)
        }
    });
    var callback_create_stripe_order = function (data) {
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
            } else {
                let message = data['message'];
                $('#apply-discount-message').text(message);
                $('#apply-discount-message').css("color", "red");
                $('#apply-discount-message').show();
            }
        }
        if (data['signature'] && data['order_no'] && data['new_price'] && data['message'] != 'Bad price') {
            checked_membership = membership_;
            if (is_pay) {
                $("#paypal-form").submit();
            }
        }
    }
}

function getProducts() {
    if (typeof base_payment_url === 'undefined') {
        // the variable is defined
        var base_payment_url = "https://payment.elsanow.co"
    }
    var url_products = `${base_payment_url}/payments/products?type=` + type_product + '&codes=' + DISCOUNT_CODE;
    $.get(
        url_products,
        function (data) {
            products = data;
        }
    )
        .fail(function () {
            console.log("error");
        });
}

function getPayments() {
    if (typeof base_payment_url === 'undefined') {
        // the variable is defined
        var base_payment_url = "https://payment.elsanow.co"
    }
    var url_payment = `${base_payment_url}/account/payments`;
    var token = 'OGHo/O0SG/hLYs0TXTitMLs1mqKKU4e/Sk9oNoJjSB4Q0C7YKgnWTZCbMy51Tl4hbLN4HNyYwgrMR0831YrHr8srHNFD/CzvE7AgZJpdj9UDGGK1EtqHe5uY7PaMwxNr0dSK8gYadmIlEKPjAtEYC87bmUtV60fRynVN8VnPxUQM5yI8r8OoujvRXgFbV6w+0rf9AIIsOX+AfZetOslGtw==';
    $.ajax({
        url: url_payment,
        type: "GET",
        beforeSend: function (xhr) {
            xhr.setRequestHeader('x-session-token', token);
            xhr.setRequestHeader('store', 'stripe');
        },
        success: function (resp) {
            console.log(resp)
        },
    })
        .fail(function () {
            alert("error");
        });
}

// Move to pay_with_paypal.js 

// var showModal = function () {
//     $("#js-elsa-signup").modal('hide');
//     var e = $(this).data("type");
//     if (!e) {
//         e = $(this).attr('data-type');
//     }
//     paypal(e);
//     checkStripe();
//     var t = $("#js-elsa-plan");
//     t.find(".item.active").removeClass("active");
//     $(".item").filter('[data-type="' + e + '"]').addClass("active");
//     $("#js-elsa-upgrade").modal("show");
// }

// var showLoginModal = function () {

//     if (!window.session_token) {

//         $("#js-elsa-signup").modal("show");
//     } else {

//         $("#js-elsa-signup").modal('hide');
//         showModal();
//     }
// }


$("document").ready(function () {
    getProducts();
    $('#js-elsa-upgrade').on('shown.bs.modal', function () {
        if (!membership_) {
            membership_ = $('.item.active').data('type');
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
    t.find(".item").on("click", function (e) {
        e.preventDefault();
        var a = $(this);
        t.find(".item.active").removeClass("active"),
            $('#paypal-form input[name="os0"]').val(a.data("type")), a.addClass("active");
        var e = $(this).data("type");
        if (!e) {
            e = $(this).attr('data-type');
        }
        paypal(e);
    }),
        $("#elsa-paypal").on("click", function () {
            check_paypal(true, $(this));
        }),
        // $(".select-plan").on("click", showLoginModal),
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
