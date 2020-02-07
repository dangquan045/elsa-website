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
    $('#load').on('click', function () {
        var msg_error = ''
        var phone = $('#mobile').val()
        var name = $('#name').val()
        var email = $('#email').val()

        if (!isPhoneValid(phone)) {
            msg_error += '<p>- Vui lòng nhập đúng định dạng số điện thoại</p>'
        }
        if (!name) {
            msg_error += '<p>- Vui lòng nhập tên</p>'
        }
        if (!validateEmail(email)) {
            msg_error += '<p>- Vui lòng nhập đúng định dạng email</p>'
        }
        if (msg_error) {
            var html_error = '<div class="alert alert-danger">' + msg_error + '</div>';
            $('#msg-err').html(html_error);
            return
        }
        $('#msg-err').html('');
        var $this = $(this);
        $this.button('loading');

        $.ajax({
            type: "GET",
            url: '/check-payment',
            data: {phone: phone},
            dataType: 'json',
            success: function (results) {
                if (results.can_payment) {
                    $('#payment-form').submit();
                } else {
                    var html_error = '<div class="alert alert-success">' +
                        'Đăng ký thành công!' +
                        '</div>';
                    $('#msg-err').html(html_error);
                    setTimeout(function () {
                        $this.button('reset');
                    }, 5 * 60 * 1000);
                }
            }
        });
    });
})
function validateEmail(email) {
    var re = /^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/;
    return re.test(String(email).toLowerCase());
}

function isPhoneValid(phone) {
    var flag = false;
    phone = phone.replace('(+84)', '0');
    phone = phone.replace('+84', '0');
    phone = phone.replace('0084', '0');
    phone = phone.replace(/ /g, '');
    if (phone !== '') {
        if (phone.length === 10) {
            flag = true;
        }
    }
    return flag;
}


function selectMembership(package) {
    var membership = 'lifetime_membership';
    if(package === 'one_year'){
        membership = 'one_year_credit';
    } else if(package === 'six_months'){
        membership = 'six_months_credit';
    } else if(package === 'three_months'){
        membership = 'three_months_credit';
    } else if(package === 'one_month'){
        membership = 'one_month_credit';
    }
     $('#membership').val(membership);
    $('html,body').animate({
        scrollTop: $("#register-form").offset().top + 300 + 360
    }, 'slow');
}