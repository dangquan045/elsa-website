"use strict";
function elsa_paypal(membership) {
    if (!membership) {
        membership = 'lifetime_membership';
    }
    $("#name_membership").text(order_description?order_description[membership]:membership);
    $("#price").text(prices.discount_prices[membership] + prices.currency.toUpperCase());
    $("#total_pay").text(prices.discount_prices[membership] + prices.currency.toUpperCase());

    $('#paypal-form input[name="item_name"]').val(membership);
    $('#paypal-form input[name="amount"]').val(prices.discount_prices[membership]);
    $('#paypal-form input[name="currency_code"]').val(prices.currency.toUpperCase());

    $('#apply-discount-message').text('');
    $('#apply-discount-message').hide();
}
const check_memership_cache = {};
var voucher = '';
var ButtonComponent;
try {
    locale = locale || 'en-VN'
} catch (error) {
    locale = 'en-VN'
}
function process_with_data(data, membership) {
    stopLoadingL();
    if (data['new_price']) {
        var price_showing = (prices.usd_require || _getParam('currency')=='usd') ? Math.round((data['new_price'] * prices.discount_prices[membership])/ prices.usd[membership]) : data['new_price']
        $('#paypal-form input[name="amount"]').val(data['new_price']);
        // $('#paypal-form input[name="currency_code"]').val(prices.currency.toUpperCase());
        // $("#total_pay").text(data['new_price'] + prices.currency.toUpperCase());
        $("#total_pay").text(price_showing + prices.currency.toUpperCase());
        $('#paypal-form input[name="item_number"]').val(`${data['discount_code']}-ELSASPEAK-${data['order_no']}`);
        $('#paypal-form input[name="custom"]').val(data['signature']);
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
        initPayPalButton({
            item_name: membership,
            item_number: `${data['discount_code']}-ELSASPEAK-${data['order_no']}`,
            value: data['new_price'],
            currency_code: (prices.usd_require || _getParam('currency')=='usd') ? 'USD' : prices.currency.toUpperCase(),
            custom_id: data['signature'],
        });
    }  
}
function _getParam(p) {
    var match = RegExp('[?&]' + p + '=([^&]*)').exec(window.location.search);
    return match && decodeURIComponent(match[1].replace(/\+/g, ' '));
}
function check_paypal() {
    // voucher = $('#discount-input').val();
    var membership = $('#paypal-form input[name="item_name"]').val();
    var price = (prices.usd_require || _getParam('currency')=='usd') ? prices.usd[membership] : prices.discount_prices[membership];
    $('#paypal-form input[name="amount"]').val(price);
    $('#paypal-form input[name="currency_code"]').val((prices.usd_require || _getParam('currency')=='usd') ? 'USD' : prices.currency.toUpperCase());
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
    if (membership in check_memership_cache) {
        process_with_data(check_memership_cache[membership], membership);
    } else {
        $.post(
            '/payment/check-discount-paypal',
            {   
                'crm_id': crm_id,
                'voucher': voucher,
                'currency':  (prices.usd_require || _getParam('currency')=='usd') ? 'USD' : prices.currency,
                'discount_code': DISCOUNT_CODE,
                'lead_source': LEAD_SOURCE,
                'web_tracking_lead_source': web_tracking_lead_source,
                'membership': membership,
                'price': price,
                'method': 'paypal'
            },
            function(data, status, xhr) {
                check_memership_cache[membership] = data
                process_with_data(data, membership);
            }
        );
    }

}
function initPayPalButton(check_data) {
    if (ButtonComponent) ButtonComponent.close();
    ButtonComponent = paypal.Buttons({
        createOrder: function(data, actions) {
            //   TODO: call server to get some params
            // This function sets up the details of the transaction, including the amount and line item details.
            stopLoadingL();
            return actions.order.create({
                purchase_units: [{
                    name: check_data.item_name,
                    sku: check_data.item_number,
                    amount: {
                        value: check_data.value,
                        currency_code: check_data.currency_code,
                        breakdown: {
                            item_total: {
                                value: check_data.value,
                                currency_code: check_data.currency_code,
                            },
                        }
                    },
                    // reference_id: '123456', //256 Required for multiple purchase units when you must update the order through PATCH
                    custom_id: check_data.custom_id, //127 (payee only)
                    // invoice_id: '234567', //127 (for both payee and payer),
                    // description: '345678',
                    // soft_descriptor: '456789',
                    // payment_instruction: '',
                    items: [{
                        name: check_data.item_name,
                        unit_amount: {
                            value: check_data.value,
                            currency_code: check_data.currency_code,
                        },
                        quantity: 1,
                        sku: check_data.item_number,
                        // description: '',
                    }],
                }],
                application_context: {
                    locale: locale || 'en-VN',
                    landing_page: 'BILLING', //LOGIN, BILLING, NO_PREFERENCE
                    shipping_preference: 'NO_SHIPPING', //GET_FROM_FILE, NO_SHIPPING, SET_PROVIDED_ADDRESS
                    return_url: `${document.location.origin}/payment/paypal1`,
                    cancel_url: document.URL,
                    user_action: 'PAY_NOW',
                    payment_method: {
                        payee_preferred: 'IMMEDIATE_PAYMENT_REQUIRED'
                    }
                }
            });
        },
        onApprove: function(data, actions) {
            console.log(data, actions);
            loadingL();
            return actions.order.capture().then(function(details) {
                // alert('Transaction completed by ' + details.payer.name.given_name + '!');
                location.href = `/payment/paypal1?amt=${check_data.value}&cc=${check_data.currency_code}&cm=${check_data.custom_id}&item_name=${check_data.item_name}&item_number=${check_data.item_number}&st=Completed&tx=${details.purchase_units[0].payments.captures[0].id}`;
            });
        },

        onError: function(err) {
            console.log(err);
        }
    })
    ButtonComponent.render('#paypal-button-container');
}
$("document").ready(function(){
    $('#js-elsa-upgrade').on('shown.bs.modal', function() {
        let membership = $('#paypal-form input[name="item_name"]').val();
        if (!membership) {
            membership = $('.item.active').data('type');
            $('#paypal-form input[name="item_name"]').val(membership);
        }
        check_paypal();
    });
    $(".js-copy").on("click",function(e){
        e.preventDefault();
        var t=$(this),
        a=$(t.attr("data-target")),
        i=document.createElement("input");
        i.style="position: absolute; left: -1000px; top: -1000px; z-index:99999",
        i.value=a.text(),
        document.getElementById("js-elsa-upgrade").appendChild(i),i.select(),
        document.execCommand("copy"),document.getElementById("js-elsa-upgrade").removeChild(i)
    });
    var t=$("#js-elsa-plan");
    t.find(".item").on("click",function(e){
        e.preventDefault();
        var a=$(this);
        t.find(".item.active").removeClass("active"),
        $('#paypal-form input[name="os0"]').val(a.data("type")),a.addClass("active");
        var e=$(this).data("type");
        if (!e) {
            e = $(this).attr('data-type');
        }
        elsa_paypal(e);
        check_paypal();
    }),
    $("#elsa-paypal").on("click",function(){
        check_paypal();
        // $("#paypal-form").submit()
    }),
    $(".select-plan").on("click",function(){
        var e=$(this).data("type");
        if (!e) {
            e = $(this).attr('data-type');
        }
        elsa_paypal(e);
        
        t.find(".item.active").removeClass("active"),
        $(".item").filter('[data-type="'+e+'"]').addClass("active");
        // check_paypal();
        $("#js-elsa-upgrade").modal("show");
    }),
    $(".btn-download").on("click",function(){
        var t="https://itunes.apple.com/us/app/elsa-speak/id1083804886";
        "Android"===e.isMobile()&&(t="https://play.google.com/store/apps/details?id=us.nobarriers.elsa"),
        "unknown"===e.isMobile()?$("html,body").animate({scrollTop:$(".section-mobile-app").offset().top},"slow"):window.location.href=t
    });
    $("#discount-button").click(function () {
        $('#apply-discount-message').text('');
        $('#apply-discount-message').hide();
        check_paypal();
    });
});
