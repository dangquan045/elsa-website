"use strict";
window.vBaseScript=function(){
    var e={isMobile:function(){var e=navigator.userAgent||navigator.vendor||window.opera;return/windows phone/i.test(e)?"Windows Phone":/android/i.test(e)?"Android":/iPad|iPhone|iPod/.test(e)&&!window.MSStream?"iOS":"unknown"},fixIE:function(){if(navigator.userAgent.match(/IEMobile\/10\.0/)){var e=document.createElement("style");e.appendChild(document.createTextNode("@-ms-viewport{width:auto!important}")),document.querySelector("head").appendChild(e)}}};
    return{
        init:function(){
            e.fixIE(),
            new Swiper("#js-elsa-members",{loop:!0,slidesPerView:"auto",spaceBetween:0,centeredSlides:!0,speed:1500,grabCursor:!0,slideToClickedSlide:!1,autoplay:{delay:500,disableOnInteraction:!1}}),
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
                $('#paypal-form input[name="os0"]').val(a.data("type")),a.addClass("active")
            }),
            $("#elsa-paypal").on("click",function(){
                check_paypal(true, $(this));
                // $("#paypal-form").submit()
            }),
            $(".select-plan").on("click",function(){
                var e=$(this).data("type");
                // $('#paypal-form input[name="os0"]').val(e),
                paypal(e);
                t.find(".item.active").removeClass("active"),
                $(".item").filter('[data-type="'+e+'"]').addClass("active"),
                $("#js-elsa-upgrade").modal("show")
            }),
            $(".btn-download").on("click",function(){
                var t="https://itunes.apple.com/us/app/elsa-speak/id1083804886";
                "Android"===e.isMobile()&&(t="https://play.google.com/store/apps/details?id=us.nobarriers.elsa"),
                "unknown"===e.isMobile()?$("html,body").animate({scrollTop:$(".section-mobile-app").offset().top},"slow"):window.location.href=t
            });
            function paypal(membership) {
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
                var membership = $('#paypal-form input[name="item_name"]').val();
                var price = prices.discount_prices[membership];
                $('#paypal-form input[name="amount"]').val(price);
                // button.button('loading');
                loading();
                $.post(
                    '/check-discount-paypal',
                    {
                        'voucher': voucher,
                        'currency': prices.currency,
                        'discount_code': DISCOUNT_CODE,
                        'lead_source': LEAD_SOURCE,
                        'membership': membership,
                        'price': price,
                        'method': 'paypal'
                    },
                    function(data, status, xhr) {
                        // alert(data);
                        // button.button('reset');
                        if (!is_pay) stopLoading();
                        if (data['new_price']) {
                            $('#paypal-form input[name="amount"]').val(data['new_price']);
                            $('#paypal-form input[name="currency_code"]').val(prices.currency.toUpperCase());
                            $("#total_pay").text(data['new_price'] + prices.currency.toUpperCase());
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
            $("#discount-button").click(function () {
                $('#apply-discount-message').text('');
                $('#apply-discount-message').hide();
                check_paypal(false, $( this ));
            });
            $('#submit-paypal').on('click', function() {
                if ($('#paypal-form input[name="custom"]').val() == ""){
                    check_paypal(true, $( this ));
                } else {
                    $("#paypal-form").submit();
                }
                
            });

        }
    }
}(),$("document").ready(function(){window.vBaseScript.init()});
