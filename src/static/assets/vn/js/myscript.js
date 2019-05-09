$(document).ready(function () {
    $('.partner').owlCarousel({
        loop: true,
        margin: 0,
        padding: 10,
        responsiveClass: true,
        responsive: {
            320: {
                items: 2,
                nav: false
            },
            600: {
                items: 2,
                nav: false
            },
            1000: {
                items: 4,
                nav: false,
                loop: false
            }
        }
    });

    $('.customer').owlCarousel({
        loop: true,
        margin: 0,
        padding: 10,
        items: 1,
        nav: true,
        responsiveClass: true,
        responsive: {
            320: {
                items: 1
            }
        }
    });

    $('.loop').owlCarousel({
        items: 3,
        loop: true,
        responsive: {
            320: {
                items: 1
            },
            600: {
                items: 3
            }
        }
    });
    $(".scrollToDangKy").click(function () {
        $('html,body').animate({scrollTop: $("#dangki").offset().top - 310}, 'slow');
    });
    $('#load').on('click', function() {
        var $this = $(this);
        $this.button('loading');
        var phone = $('#mobile').val()
        $.ajax({
        type: "GET",
        url: '/check-payment',
        data: {phone: phone},
        dataType: 'json',
        success: function (results) {
           if(results.can_payment){
               $('#payment-form').submit();
           }else{
               var html_error = '<div class="alert alert-success">' +
                   'Đăng ký thành công!' +
                   '</div>';
               $('#msg-err').html(html_error);
                setTimeout(function() {
                   $this.button('reset');
               }, 5 * 60 * 1000);
           }
        }
    });
    });
})
