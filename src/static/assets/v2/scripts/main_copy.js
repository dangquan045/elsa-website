"use strict";
function paypal(membership) {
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
function check_paypal(is_pay, button) {
    // voucher = $('#discount-input').val();
    var voucher = '';
    let membership = $('#paypal-form input[name="item_name"]').val();
    if (!membership) {
        membership = 'lifetime_membership';
        $('#paypal-form input[name="item_name"]').val(membership);
    }
    var price = prices.usd ? prices.usd[membership] : prices.discount_prices[membership];
    $('#paypal-form input[name="amount"]').val(price);
    $('#paypal-form input[name="currency_code"]').val(prices.usd ? 'USD' : prices.currency.toUpperCase());
    // button.button('loading');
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
    $.post(
        '/payment/check-discount-paypal',
        {   
            'crm_id': crm_id,
            'voucher': voucher,
            'currency':  prices.usd ? 'USD' : prices.currency,
            'discount_code': DISCOUNT_CODE,
            'lead_source': LEAD_SOURCE,
            'web_tracking_lead_source': web_tracking_lead_source,
            'membership': membership,
            'price': price,
            'method': 'paypal'
        },
        function(data, status, xhr) {
            // alert(data);
            // button.button('reset');
            if (!is_pay) stopLoadingL();
            if (data['new_price']) {
                var price_showing = prices.usd ? Math.round((data['new_price'] * prices.discount_prices[membership])/ prices.usd[membership]) : data['new_price']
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
                if (is_pay) {
                    $("#paypal-form").submit();
                }
            }  
        }
    );
}
// window.vBaseScript=function(){
//     var e={isMobile:function(){var e=navigator.userAgent||navigator.vendor||window.opera;return/windows phone/i.test(e)?"Windows Phone":/android/i.test(e)?"Android":/iPad|iPhone|iPod/.test(e)&&!window.MSStream?"iOS":"unknown"},fixIE:function(){if(navigator.userAgent.match(/IEMobile\/10\.0/)){var e=document.createElement("style");e.appendChild(document.createTextNode("@-ms-viewport{width:auto!important}")),document.querySelector("head").appendChild(e)}}};
//     return{
//         init:function(){
//             e.fixIE();
//             new Swiper("#js-elsa-members",{loop:!0,slidesPerView:"auto",spaceBetween:0,centeredSlides:!0,speed:1500,grabCursor:!0,slideToClickedSlide:!1,autoplay:{delay:500,disableOnInteraction:!1}});
//         }
//     }
// }();
$("document").ready(function(){
    $('#js-elsa-upgrade').on('shown.bs.modal', function() {
        let membership = $('#paypal-form input[name="item_name"]').val();
        if (!membership) {
            membership = $('.item.active').data('type');
            $('#paypal-form input[name="item_name"]').val(membership);
        }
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
        paypal(e);
    }),
    $("#elsa-paypal").on("click",function(){
        check_paypal(true, $(this));
        // $("#paypal-form").submit()
    }),
    $(".select-plan").on("click",function(){
        var e=$(this).data("type");
        if (!e) {
            e = $(this).attr('data-type');
        }
        paypal(e);
        t.find(".item.active").removeClass("active"),
        $(".item").filter('[data-type="'+e+'"]').addClass("active")
        $("#js-elsa-upgrade").modal("show")
    }),
    $(".btn-download").on("click",function(){
        var t="https://itunes.apple.com/us/app/elsa-speak/id1083804886";
        "Android"===e.isMobile()&&(t="https://play.google.com/store/apps/details?id=us.nobarriers.elsa"),
        "unknown"===e.isMobile()?$("html,body").animate({scrollTop:$(".section-mobile-app").offset().top},"slow"):window.location.href=t
    });
    $("#discount-button").click(function () {
        $('#apply-discount-message').text('');
        $('#apply-discount-message').hide();
        check_paypal(false, $( this ));
    });
    $('#submit-paypal').on('click', function(e) {
        e.preventDefault();
        if (!$('#paypal-form input[name="custom"]').val() || !$('#paypal-form input[name="item_number"]').val()){
            check_paypal(true, $( this ));
        } else {
            $("#paypal-form").submit();
        }
        return false;
    });
    // window.vBaseScript.init();
});
